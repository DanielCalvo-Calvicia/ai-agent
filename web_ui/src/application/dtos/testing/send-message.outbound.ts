import type { JsonObject, JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Send Message
// =============================================================================

/** SendMessageOutboundDTO is the answer to a message: the request as sent (without its token), the envelope untouched and the time it took. */
export interface SendMessageOutboundDTO {
  /** traceId is the `request_id` of the message: the id of its events. */
  readonly traceId: string;
  readonly request: JsonObject;
  readonly httpStatus: number;
  readonly envelope: JsonValue;
  readonly elapsedMs: number;
  readonly success: boolean;
  readonly response: string;
  readonly awaitingUserInput: boolean;
  readonly pauseId: string | undefined;
}
