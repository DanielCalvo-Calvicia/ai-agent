import { START_SESSION_PATH, startSessionRequestSchema } from '@/contracts/api/v1/sessions/sessions.contract';
import type { StartSessionPort } from '@/application/public/testing';
import { defineRoute, fromBody } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';

// =============================================================================
// START SESSION ROUTE
// =============================================================================

const parseBody = fromBody(startSessionRequestSchema);

/** START_SESSION_ROUTE declares where the start-session handler is served. */
export const START_SESSION_ROUTE = { method: 'POST', path: START_SESSION_PATH } as const;

/** createStartSessionHandler starts a session through `POST /session/start` with the body the page built. */
export function createStartSessionHandler(startSession: StartSessionPort, options: HandlerOptions) {
  return defineRoute(
    { name: 'start-session', method: 'POST', parse: parseBody, run: (input) => startSession.execute(input), toBody: (value) => value },
    options,
  );
}
