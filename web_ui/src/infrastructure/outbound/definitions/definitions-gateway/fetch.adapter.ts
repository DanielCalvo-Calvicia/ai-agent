import { type AppError, createAppError } from '@/domain/base/app-error';
import type { JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import { agentDefinitionResultSchema } from '@/contracts/agent/definitions.contract';
import { ErrAgentAnswerInvalid, ErrAgentRejected, ErrAgentUnreachable, ErrNotFound, ErrPackNotFound, ErrPackReadOnly, ErrUnauthorized } from '@/application/public/shared';
import type {
  CreatedDefinitionOutboundDTO,
  DefinitionOutboundDTO,
  DefinitionsGatewayPort,
  DependentsOutboundDTO,
  NameListOutboundDTO,
  RemovedDefinitionOutboundDTO,
} from '@/application/public/definitions';
import { errorOfStatus } from '../../_shared/agent-http/call-agent';
import type { AgentTransport } from '../../_shared/agent-http/agent-transport';
import { encodeName } from '../../_shared/agent-http/encode-name';

// =============================================================================
// DEFINITIONS GATEWAY (FETCH)
// =============================================================================

/**
 * adminPath is the address of the definitions of one kind of one pack: `/admin/definitions/{pack}/{kind}` (ADR-025). A price list belongs to the
 * providers and to no pack, so it has its own address, `/admin/prices`, and the pack is not used.
 */
function adminPath(pack: string, kind: string): string {
  if (kind === 'price_list') return '/admin/prices';
  return `/admin/definitions/${encodeURIComponent(pack)}/${encodeURIComponent(kind)}`;
}

/** REFUSALS are the error codes of the service that the page tells apart when the answer is a refusal inside a 200: the others stay a refusal it does not know. */
const REFUSALS: Readonly<Record<string, AppError>> = {
  PACK_NOT_FOUND: ErrPackNotFound,
  PACK_READ_ONLY: ErrPackReadOnly,
  DEFINITION_NOT_FOUND: ErrNotFound,
};

/**
 * FetchDefinitionsGateway calls the admin routes of the service with the admin token. A create is always
 * create-only (`If-None-Match: *`): the service answers 409 for a name that exists and writes nothing, so a
 * definition can never be overwritten from here, whatever the page asks.
 */
export class FetchDefinitionsGateway implements DefinitionsGatewayPort {
  constructor(
    private readonly transport: AgentTransport,
    private readonly bearer: () => string | undefined,
  ) {}

  async readDefinition(pack: string, kind: string, name: string): Promise<Result<DefinitionOutboundDTO, AppError>> {
    const answer = await this.call('GET', `${adminPath(pack, kind)}/${encodeName(name)}`);
    if (!answer.ok) return answer;
    if (answer.value.content === undefined || answer.value.content === null) return err(ErrAgentAnswerInvalid);
    return ok({ pack, kind, name, content: answer.value.content as JsonValue });
  }

  async listNames(pack: string, kind: string): Promise<Result<NameListOutboundDTO, AppError>> {
    const answer = await this.call('GET', adminPath(pack, kind));
    if (!answer.ok) return answer;
    return ok({ names: answer.value.names ?? [] });
  }

  async listDependents(pack: string, kind: string, name: string): Promise<Result<DependentsOutboundDTO, AppError>> {
    const answer = await this.call('GET', `${adminPath(pack, kind)}/${encodeName(name)}/dependents`);
    if (!answer.ok) return answer;
    return ok({ names: answer.value.names ?? [] });
  }

  async createDefinition(pack: string, kind: string, name: string, content: JsonValue): Promise<Result<CreatedDefinitionOutboundDTO, AppError>> {
    const answer = await this.call('PUT', `${adminPath(pack, kind)}/${encodeName(name)}`, { content }, { 'If-None-Match': '*' });
    if (!answer.ok) return answer;
    return ok({ pack, kind, name, version: answer.value.version ?? 0 });
  }

  async removeDefinition(pack: string, kind: string, name: string): Promise<Result<RemovedDefinitionOutboundDTO, AppError>> {
    const answer = await this.call('DELETE', `${adminPath(pack, kind)}/${encodeName(name)}`);
    if (!answer.ok) return answer;
    return ok({ pack, kind, name, version: answer.value.version ?? 0 });
  }

  private async call(method: 'GET' | 'PUT' | 'DELETE', path: string, body?: unknown, headers?: Record<string, string>) {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    let reply;
    try {
      reply = await this.transport.request({ method, path, body, bearer: token, headers });
    } catch (cause) {
      return err(createAppError(ErrAgentUnreachable.code, cause));
    }
    const parsed = agentDefinitionResultSchema.safeParse(reply.json);
    if (reply.status < 200 || reply.status >= 300) {
      const refusal = errorOfStatus(reply.status, reply.json);
      const problems = parsed.success ? (parsed.data.data.problems ?? []).filter((entry): entry is string => typeof entry === 'string') : [];
      return err(problems.length > 0 ? { ...refusal, problems } : refusal);
    }
    if (!parsed.success) return err(createAppError(ErrAgentAnswerInvalid.code, parsed.error));
    if (parsed.data.data.success) return ok(parsed.data.data);
    // The service answers a refusal of a definition inside a 200 (`success: false`, `error_code`): the codes the page knows are told apart, anything with reasons is a rejection.
    const known = REFUSALS[parsed.data.data.error_code ?? ''];
    if (known !== undefined) return err(known);
    const reasons = (parsed.data.data.problems ?? []).filter((entry): entry is string => typeof entry === 'string');
    return err(reasons.length > 0 ? { ...ErrAgentRejected, problems: reasons } : ErrAgentAnswerInvalid);
  }
}
