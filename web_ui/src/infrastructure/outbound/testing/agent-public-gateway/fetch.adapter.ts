import { type AppError, createAppError } from '@/domain/base/app-error';
import type { JsonObject, JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import type { AgentAnswerOutboundDTO, AgentPublicGatewayPort } from '@/application/public/testing';
import { ErrAgentAnswerInvalid, ErrAgentUnreachable } from '@/application/public/shared';
import type { AgentTransport } from '../../_shared/agent-http/agent-transport';

// =============================================================================
// AGENT PUBLIC GATEWAY (FETCH)
// =============================================================================

/** SEND_MESSAGE_TIMEOUT_MS bounds a message: the service chains several model calls, so a normal answer takes many seconds. */
export const SEND_MESSAGE_TIMEOUT_MS = 120_000;

/**
 * FetchAgentPublicGateway calls the three public routes with the body it is given and returns the envelope as
 * it came, whatever the status: a refusal inside the envelope is an answer. It fails only when the service cannot
 * be reached or the body is not JSON. No token of this project is sent: these routes have none.
 */
export class FetchAgentPublicGateway implements AgentPublicGatewayPort {
  constructor(private readonly transport: AgentTransport) {}

  startSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    return this.post('/session/start', body, undefined);
  }

  sendMessage(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    return this.post('/session/message', body, SEND_MESSAGE_TIMEOUT_MS);
  }

  endSession(body: JsonObject): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    return this.post('/session/end', body, undefined);
  }

  private async post(path: string, body: JsonObject, timeoutMs: number | undefined): Promise<Result<AgentAnswerOutboundDTO, AppError>> {
    let reply;
    try {
      reply = await this.transport.request({ method: 'POST', path, body, timeoutMs });
    } catch (cause) {
      return err(createAppError(ErrAgentUnreachable.code, cause));
    }
    if (reply.json === undefined) return err(ErrAgentAnswerInvalid);
    return ok({ httpStatus: reply.status, envelope: reply.json as JsonValue });
  }
}
