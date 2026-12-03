import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// View Screen State
// =============================================================================

/** ViewScreenStateOutboundDTO is what one table of the Dashboard shows. */
export interface ViewScreenStateOutboundDTO {
  readonly view: string | undefined;
  readonly entry: string | undefined;
  /** status: `unavailable` means the switch of the view is off in the service. */
  readonly status: 'idle' | 'loading' | 'ready' | 'unavailable' | 'failed';
  readonly content: JsonValue | undefined;
  readonly errorCode: string | undefined;
}
