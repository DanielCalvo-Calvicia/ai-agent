import type { AppError } from '../../../../domain/base/app-error';
import type { JsonObject } from '../../../../domain/base/json-value';
import type { Result } from '../../../../domain/base/result';
import type { AgentAnswerOutboundDTO } from '../../../dtos/testing/agent-answer.outbound';

// =============================================================================
// AGENT PUBLIC GATEWAY PORT
// =============================================================================

/**
 * AgentPublicGatewayPort calls the three public routes of the service (`/session/start`, `/session/message`,
 * `/session/end`) with the body it is given and returns the envelope untouched. It fails only when the service
 * cannot be reached or the answer is not an envelope; a refusal inside the envelope is an answer like any other.
 */
export interface AgentPublicGatewayPort {
  startSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>>;
  sendMessage(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>>;
  endSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>>;
}
