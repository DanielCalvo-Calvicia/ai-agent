import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// End Session
// =============================================================================

/** EndSessionOutboundDTO is the answer to ending a session. */
export interface EndSessionOutboundDTO {
  readonly httpStatus: number;
  readonly envelope: JsonValue;
  readonly elapsedMs: number;
}
