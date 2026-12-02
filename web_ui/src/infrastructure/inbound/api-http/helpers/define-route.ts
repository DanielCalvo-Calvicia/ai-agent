import type { ZodType, z } from 'zod';
import type { AppError } from '@/domain/base/app-error';
import type { Result } from '@/domain/base/result';
import { errorResponse } from '../errors/api-errors';
import { jsonResponse } from '../response/json-response';
import type { HandlerOptions, RouteHandler } from './handler-options';
import { isAllowedOrigin } from './origin-check';
import { readJsonBody } from './read-json-body';

// =============================================================================
// DEFINE ROUTE
// =============================================================================

/** RouteSpec describes one operation: its method, how to read what it needs from the request, the call and the answer. */
export interface RouteSpec<Input, Value> {
  readonly name: string;
  readonly method: 'GET' | 'POST' | 'DELETE';
  /** parse (async) reads the input from the request (its path, its query or its body); undefined means the request is not valid. */
  readonly parse: (request: Request) => Promise<Input | undefined>;
  /** run calls the inbound port with the input. */
  readonly run: (input: NoInfer<Input>) => Promise<Result<Value, AppError>>;
  /** toBody shapes the value of a success for the response contract. */
  readonly toBody: (value: Value) => unknown;
}

/** fromBody reads the JSON body of a request and checks it against a schema; undefined when it is not valid. */
export function fromBody<Schema extends ZodType>(schema: Schema): (request: Request) => Promise<z.output<Schema> | undefined> {
  return async (request) => {
    const parsed = schema.safeParse(await readJsonBody(request));
    return parsed.success ? parsed.data : undefined;
  };
}

/**
 * defineRoute builds the handler of one operation: check the method, check the origin of a request that changes
 * something, read the input, call the port, encode the answer or the mapped error. The logger gets the route and codes only.
 */
export function defineRoute<Input, Value>(spec: RouteSpec<Input, Value>, options: HandlerOptions): RouteHandler {
  return async (request) => {
    if (request.method !== spec.method) {
      return errorResponse('MethodNotAllowed', { Allow: spec.method });
    }
    if (spec.method !== 'GET' && !isAllowedOrigin(request, options.siteOrigin)) {
      options.logger.warn('api.origin_refused', { route: spec.name });
      return errorResponse('OriginNotAllowed');
    }
    try {
      const input = await spec.parse(request);
      if (input === undefined) return errorResponse('InvalidRequest');
      const result = await spec.run(input);
      if (!result.ok) {
        options.logger.warn('api.refused', { route: spec.name, code: result.error.code });
        return errorResponse(result.error);
      }
      return jsonResponse(200, spec.toBody(result.value));
    } catch (error) {
      options.logger.error('api.crashed', { route: spec.name, error: error instanceof Error ? error.name : 'unknown' });
      return errorResponse('InternalError');
    }
  };
}
