import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Agent Answer
// =============================================================================

/** AgentAnswerOutboundDTO is what the service answered to a public route: the HTTP status and the envelope exactly as it came. */
export interface AgentAnswerOutboundDTO {
  readonly httpStatus: number;
  readonly envelope: JsonValue;
}
