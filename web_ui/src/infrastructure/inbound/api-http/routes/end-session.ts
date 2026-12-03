import { END_SESSION_PATH, endSessionRequestSchema } from '@/contracts/api/v1/sessions/sessions.contract';
import type { EndSessionPort } from '@/application/public/testing';
import { defineRoute, fromBody } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';

// =============================================================================
// END SESSION ROUTE
// =============================================================================

const parseBody = fromBody(endSessionRequestSchema);

/** END_SESSION_ROUTE declares where the end-session handler is served. */
export const END_SESSION_ROUTE = { method: 'POST', path: END_SESSION_PATH } as const;

/** createEndSessionHandler ends a session through `POST /session/end`. */
export function createEndSessionHandler(endSession: EndSessionPort, options: HandlerOptions) {
  return defineRoute(
    { name: 'end-session', method: 'POST', parse: parseBody, run: (input) => endSession.execute(input), toBody: (value) => value },
    options,
  );
}
