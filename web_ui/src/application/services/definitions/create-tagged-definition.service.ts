import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err, ok } from '../../../domain/base/result';
import { definitionFile } from '../../../domain/definitions/operations/definition-file';
import { type ChainEntry, orderChain } from '../../../domain/definitions/operations/order-chain';
import { rewriteReferences } from '../../../domain/definitions/operations/rewrite-references';
import { taggedName } from '../../../domain/definitions/operations/tagged-name';
import { isEditableKind, newDefinitionKind } from '../../../domain/definitions/value-objects/definition-kind';
import { newPackFor } from '../../../domain/definitions/value-objects/definition-pack';
import { newDefinitionName } from '../../../domain/definitions/value-objects/definition-name';
import { newTag } from '../../../domain/definitions/value-objects/tag';
import type { ChainFailureOutboundDTO } from '../../dtos/definitions/chain-failure.outbound';
import type { CreateTaggedDefinitionInboundDTO } from '../../dtos/definitions/create-tagged-definition.inbound';
import type { CreateTaggedDefinitionOutboundDTO } from '../../dtos/definitions/create-tagged-definition.outbound';
import { ErrChainRolledBack, ErrCreateFailed, ErrKindReadOnly, ErrListDependentsFailed } from '../../errors/definitions';
import type { CreateTaggedDefinitionPort } from '../../ports/inbound/definitions/create-tagged-definition.port';
import type { DefinitionsGatewayPort } from '../../ports/outbound/definitions/definitions-gateway.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';

// =============================================================================
// CREATE TAGGED DEFINITION SERVICE
// =============================================================================

/**
 * CreateTaggedDefinitionService makes `<name>_<tag>` from the stored content of a definition and never overwrites
 * anything: every create is create-only, so the service itself refuses a name that exists. With the chain, it also copies
 * what uses the definition, in dependency order (a prompt, a step, a flow, a profile), each pointing at the new names.
 * If any of them is refused, the ones already created in this chain are removed again (they are tagged versions made
 * here, so removing them is allowed) and the failure says which one was refused and what was rolled back.
 */
export class CreateTaggedDefinitionService implements CreateTaggedDefinitionPort {
  constructor(
    private readonly gateway: DefinitionsGatewayPort,
    private readonly logger: LoggerPort,
  ) {}

  async execute(input: CreateTaggedDefinitionInboundDTO): Promise<Result<CreateTaggedDefinitionOutboundDTO, AppError>> {
    const kind = newDefinitionKind(input.kind);
    if (!kind.ok) return err(kind.error);
    if (!isEditableKind(kind.value)) return err(ErrKindReadOnly);
    const pack = newPackFor(kind.value, input.pack);
    if (!pack.ok) return err(pack.error);
    const name = newDefinitionName(kind.value, input.name);
    if (!name.ok) return err(name.error);
    const tag = newTag(input.tag);
    if (!tag.ok) return err(tag.error);

    const original: ChainEntry = { kind: kind.value, name: name.value };
    let dependents: readonly ChainEntry[] = [];
    if (input.withChain) {
      const found = await this.collectDependents(pack.value, original);
      if (!found.ok) return err(found.error);
      dependents = orderChain(found.value);
    }
    const chain: readonly ChainEntry[] = [original, ...dependents];
    const renames = new Map<string, string>();
    for (const entry of chain) renames.set(`${entry.kind}/${entry.name}`, taggedName(entry.kind, entry.name, tag.value));

    const created: ChainEntry[] = [];
    for (const entry of chain) {
      const newName = renames.get(`${entry.kind}/${entry.name}`) as string;
      const edited = entry === original ? input.content : undefined;
      const stored = edited === undefined ? await this.gateway.readDefinition(pack.value, entry.kind, entry.name) : undefined;
      const content = edited ?? (stored !== undefined && stored.ok ? stored.value.content : undefined);
      const written = content !== undefined ? await this.gateway.createDefinition(pack.value, entry.kind, newName, rewriteReferences(entry.kind, content, newName, renames)) : (stored as Exclude<typeof stored, undefined>);
      if (!written.ok) {
        this.logger.warn('definitions.create_refused', { code: written.error.code, created: created.length });
        return err(await this.fail(pack.value, entry, newName, written.error, created));
      }
      created.push({ kind: entry.kind, name: newName });
    }
    this.logger.info('definitions.created', { count: created.length });
    return ok({ created: created.map((entry) => ({ pack: input.pack, kind: entry.kind, name: entry.name, file: definitionFile(pack.value, entry.kind, entry.name) })) });
  }

  /** collectDependents finds everything that uses the definition inside its pack (a chain never crosses packs), and what uses that, once each. */
  private async collectDependents(pack: string, original: ChainEntry): Promise<Result<readonly ChainEntry[], AppError>> {
    const seen = new Set<string>([`${original.kind}/${original.name}`]);
    const queue: ChainEntry[] = [original];
    const found: ChainEntry[] = [];
    while (queue.length > 0) {
      const current = queue.shift() as ChainEntry;
      const listed = await this.gateway.listDependents(pack, current.kind, current.name);
      if (!listed.ok) return err(joinErrors(ErrListDependentsFailed, listed.error));
      for (const text of listed.value.names) {
        const slash = text.indexOf('/');
        if (slash <= 0 || seen.has(text)) continue;
        seen.add(text);
        const entry: ChainEntry = { kind: text.slice(0, slash), name: text.slice(slash + 1) };
        found.push(entry);
        queue.push(entry);
      }
    }
    return ok(found);
  }

  /** fail removes the versions this chain already created, newest first, and describes what happened. */
  private async fail(pack: string, refused: ChainEntry, newName: string, refusal: AppError, created: readonly ChainEntry[]): Promise<AppError> {
    if (created.length === 0) return joinErrors(ErrCreateFailed, refusal);
    const rolledBack: string[] = [];
    const stuck: string[] = [];
    for (const entry of [...created].reverse()) {
      const removed = await this.gateway.removeDefinition(pack, entry.kind, entry.name);
      (removed.ok ? rolledBack : stuck).push(`${entry.kind}/${entry.name}`);
    }
    const failure: ChainFailureOutboundDTO = { refused: `${refused.kind}/${newName}`, refusal, rolledBack, stuck };
    return { code: ErrChainRolledBack.code, cause: failure };
  }
}
