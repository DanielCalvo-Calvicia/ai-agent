import type { ZodType } from 'zod';
import { type AppError, createAppError } from '@/domain/base/app-error';
import { type Result, err, ok } from '@/domain/base/result';
import { ErrAgentAnswerInvalid, ErrAgentRejected, ErrAgentUnreachable, ErrDefinitionExists, ErrNotFound, ErrSwitchOff, ErrUnauthorized } from '@/application/public/shared';
import type { AgentRequest, AgentTransport } from './agent-transport';

// =============================================================================
// CALL AGENT
// =============================================================================

/**
 * errorOfStatus turns a refusal of the service into an error of the application. A 404 with the body of an
 * unknown route (`{"detail":"Not Found"}`) means the switch of the group is off; a 404 with an envelope is a
 * thing that is not there. Nothing the service wrote is kept: only the code.
 */
export function errorOfStatus(status: number, json: unknown): AppError {
  if (status === 404) {
    const unknownRoute = typeof json === 'object' && json !== null && (json as { detail?: unknown }).detail === 'Not Found';
    return unknownRoute ? ErrSwitchOff : ErrNotFound;
  }
  if (status === 401 || status === 403) return ErrUnauthorized;
  if (status === 409) return ErrDefinitionExists;
  if (status >= 500) return ErrAgentUnreachable;
  return ErrAgentRejected;
}

/**
 * callAgent sends one call and returns the parsed answer, or the error: the service could not be reached
 * (ErrAgentUnreachable, the cause kept for the log), it refused (errorOfStatus) or it answered in a shape
 * the contract does not know (ErrAgentAnswerInvalid).
 */
export async function callAgent<T>(transport: AgentTransport, call: AgentRequest, schema: ZodType<T>): Promise<Result<T, AppError>> {
  let reply;
  try {
    reply = await transport.request(call);
  } catch (cause) {
    return err(createAppError(ErrAgentUnreachable.code, cause));
  }
  if (reply.status < 200 || reply.status >= 300) return err(errorOfStatus(reply.status, reply.json));
  const parsed = schema.safeParse(reply.json);
  return parsed.success ? ok(parsed.data) : err(createAppError(ErrAgentAnswerInvalid.code, parsed.error));
}
