import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Start Session
// =============================================================================

/** StartSessionOutboundDTO is the session that was started, with the request that was sent and the envelope that came back. */
export interface StartSessionOutboundDTO {
  readonly sessionId: string;
  readonly userId: string;
  readonly request: JsonValue;
  readonly httpStatus: number;
  readonly envelope: JsonValue;
  readonly elapsedMs: number;
}
