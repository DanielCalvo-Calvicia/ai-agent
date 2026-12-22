import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Definition Form State
// =============================================================================

/** DefinitionFormStateOutboundDTO is what the form that makes a new tagged version shows. */
export interface DefinitionFormStateOutboundDTO {
  readonly pack: string | undefined;
  readonly kind: string | undefined;
  readonly name: string | undefined;
  /** original is the stored content the new version starts from (read only). */
  readonly original: JsonValue | undefined;
  /** draft is what the user is editing: a copy of the original that the new version is made from. */
  readonly draft: JsonValue | undefined;
  readonly tag: string;
  /** tagErrorCode is set when the typed tag is not `v<major>-<minor>`. */
  readonly tagErrorCode: string | undefined;
  readonly withChain: boolean;
  /** dependents are what uses the definition: the chain, if the user asks for it. */
  readonly dependents: readonly string[];
  /** status: `unavailable` means the admin switch is off in the service. */
  readonly status: 'idle' | 'loading' | 'ready' | 'saving' | 'saved' | 'failed' | 'unavailable';
  readonly created: readonly { readonly pack: string; readonly kind: string; readonly name: string; readonly file: string }[];
  readonly rolledBack: readonly string[];
  readonly errorCode: string | undefined;
  /** problems are the reasons the service gave when it refused the definition. */
  readonly problems: readonly string[];
}
