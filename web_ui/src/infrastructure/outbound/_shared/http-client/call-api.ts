import type { ZodType } from 'zod';
import { type AppError, createAppError } from '@/domain/base/app-error';
import { type Result, err, ok } from '@/domain/base/result';
import { errorResponseSchema } from '@/contracts/api/v1/errors.contract';
import { ErrAgentUnreachable } from '@/application/public/shared';
import type { HttpTransport } from './http-transport';

// =============================================================================
// CALL API
// =============================================================================

/** ApiCall describes one request to this project's server and the contract of its success answer. */
export interface ApiCall<T> {
  readonly method: 'GET' | 'POST' | 'DELETE';
  readonly path: string;
  readonly body?: unknown;
  readonly success: ZodType<T>;
}

/**
 * callApi sends a request and turns the answer into a Result. A network failure or an answer that is not in
 * the contract is AgentUnreachable with the cause kept; an error body becomes an AppError with its code, the
 * code of the failure under it (so `isCausedBy` still finds "the switch is off") and, for a refused chain, what it did.
 * The browser never sees a message of the service.
 */
export async function callApi<T>(transport: HttpTransport, call: ApiCall<T>): Promise<Result<T, AppError>> {
  let reply;
  try {
    reply = await transport.request(call.method, call.path, call.body);
  } catch (cause) {
    return err(createAppError(ErrAgentUnreachable.code, cause));
  }
  if (reply.status >= 200 && reply.status < 300) {
    const parsed = call.success.safeParse(reply.json);
    return parsed.success ? ok(parsed.data) : err(createAppError(ErrAgentUnreachable.code, parsed.error));
  }
  const failure = errorResponseSchema.safeParse(reply.json);
  if (!failure.success) return err(createAppError(ErrAgentUnreachable.code, { status: reply.status }));
  const { code, cause, chain, problems } = failure.data.error;
  if (chain !== undefined) {
    const refusal = chain.problems === undefined ? createAppError(chain.refusalCode) : { ...createAppError(chain.refusalCode), problems: chain.problems };
    return err({ code, cause: { refused: chain.refused, refusal, rolledBack: chain.rolledBack, stuck: chain.stuck } });
  }
  const failed = cause === undefined ? createAppError(code) : createAppError(code, createAppError(cause));
  return err(problems === undefined ? failed : { ...failed, problems });
}
