import { type AppError, isCausedBy, problemsOf, rootCode } from '../../../domain/base/app-error';
import type { JsonValue } from '../../../domain/base/json-value';
import { ObservableStore } from '../../../domain/base/observable-store';
import { proposeTag } from '../../../domain/definitions/operations/propose-tag';
import { validateTag } from '../../../domain/definitions/value-objects/tag';
import type { ChainFailureOutboundDTO } from '../../dtos/definitions/chain-failure.outbound';
import type { DefinitionFormStateOutboundDTO } from '../../dtos/definitions/definition-form-state.outbound';
import { ErrChainRolledBack } from '../../errors/definitions';
import { ErrSwitchOff } from '../../errors/shared';
import type { CreateTaggedDefinitionPort } from '../../ports/inbound/definitions/create-tagged-definition.port';
import type { DefinitionFormScreenPort } from '../../ports/inbound/definitions/definition-form-screen.port';
import type { ListDependentsPort } from '../../ports/inbound/definitions/list-dependents.port';
import type { ReadDefinitionPort } from '../../ports/inbound/definitions/read-definition.port';
import type { RemoveTaggedDefinitionPort } from '../../ports/inbound/definitions/remove-tagged-definition.port';
import type { ListDefinitionNamesPort } from '../../ports/inbound/definitions/list-definition-names.port';

// =============================================================================
// DEFINITION FORM SCREEN SERVICE
// =============================================================================

const IDLE: DefinitionFormStateOutboundDTO = {
  pack: undefined,
  kind: undefined,
  name: undefined,
  original: undefined,
  draft: undefined,
  tag: '',
  tagErrorCode: undefined,
  withChain: false,
  dependents: [],
  status: 'idle',
  created: [],
  rolledBack: [],
  errorCode: undefined,
  problems: [],
};

/** DefinitionFormScreenService drives the form that makes a new tagged version: the tag is typed by the user and only proposed here. */
export class DefinitionFormScreenService extends ObservableStore<DefinitionFormStateOutboundDTO> implements DefinitionFormScreenPort {
  constructor(
    private readonly readDefinition: ReadDefinitionPort,
    private readonly listDependents: ListDependentsPort,
    private readonly createTagged: CreateTaggedDefinitionPort,
    private readonly removeTagged: RemoveTaggedDefinitionPort,
    private readonly names: ListDefinitionNamesPort,
  ) {
    super(IDLE);
  }

  async open(pack: string, kind: string, name: string): Promise<void> {
    this.setState({ ...IDLE, pack, kind, name, status: 'loading' });
    const stored = await this.readDefinition.execute({ pack, kind, name });
    if (!stored.ok) return this.fail(stored.error);
    const dependents = await this.listDependents.execute({ pack, kind, name });
    if (!dependents.ok) return this.fail(dependents.error);
    const existing = await this.names.execute({ pack, kind });
    const tag = proposeTag(kind, name, existing.ok ? existing.value.names : []);
    this.setState({
      ...IDLE,
      pack,
      kind,
      name,
      original: stored.value.content,
      draft: stored.value.content,
      tag,
      tagErrorCode: undefined,
      dependents: dependents.value.names,
      status: 'ready',
    });
  }

  close(): void {
    this.setState(IDLE);
  }

  setDraft(content: JsonValue): void {
    const state = this.getState();
    this.setState({ ...state, draft: content, status: state.status === 'saved' ? 'ready' : state.status });
  }

  setTag(text: string): void {
    const state = this.getState();
    this.setState({ ...state, tag: text, tagErrorCode: validateTag(text)?.code, status: state.status === 'saved' ? 'ready' : state.status });
  }

  setWithChain(value: boolean): void {
    this.setState({ ...this.getState(), withChain: value });
  }

  async save(): Promise<void> {
    const state = this.getState();
    if (state.pack === undefined || state.kind === undefined || state.name === undefined || state.status === 'saving') return;
    const tagError = validateTag(state.tag);
    if (tagError !== undefined) {
      this.setState({ ...state, tagErrorCode: tagError.code });
      return;
    }
    this.setState({ ...state, status: 'saving', errorCode: undefined, rolledBack: [], created: [], problems: [] });
    const made = await this.createTagged.execute({ pack: state.pack, kind: state.kind, name: state.name, tag: state.tag, withChain: state.withChain, content: state.draft });
    const after = this.getState();
    if (made.ok) {
      this.setState({ ...after, status: 'saved', created: made.value.created });
      return;
    }
    const failure = made.error.code === ErrChainRolledBack.code ? (made.error.cause as ChainFailureOutboundDTO) : undefined;
    this.setState({
      ...after,
      status: isCausedBy(made.error, ErrSwitchOff) ? 'unavailable' : 'failed',
      errorCode: failure === undefined ? rootCode(made.error) : rootCode(failure.refusal),
      rolledBack: failure === undefined ? [] : failure.rolledBack,
      problems: failure === undefined ? problemsOf(made.error) : problemsOf(failure.refusal),
    });
  }

  async remove(pack: string, kind: string, name: string): Promise<void> {
    const state = this.getState();
    this.setState({ ...state, status: 'saving', errorCode: undefined });
    const removed = await this.removeTagged.execute({ pack, kind, name });
    if (!removed.ok) {
      this.setState({ ...this.getState(), status: isCausedBy(removed.error, ErrSwitchOff) ? 'unavailable' : 'failed', errorCode: rootCode(removed.error), problems: [] });
      return;
    }
    this.setState({ ...this.getState(), status: 'ready', errorCode: undefined });
  }

  private fail(error: AppError): void {
    const state = this.getState();
    this.setState({ ...state, status: isCausedBy(error, ErrSwitchOff) ? 'unavailable' : 'failed', errorCode: error.code });
  }
}
