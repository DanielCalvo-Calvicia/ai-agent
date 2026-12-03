import { TRACES_PATH } from '@/contracts/api/v1/traces/traces.contract';
import type { ListTracesPort } from '@/application/public/trace';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { queryOf } from '../helpers/path-params';

// =============================================================================
// LIST TRACES ROUTE
// =============================================================================

/** LIST_TRACES_ROUTE declares where the list-traces handler is served. */
export const LIST_TRACES_ROUTE = { method: 'GET', path: TRACES_PATH } as const;

/** createListTracesHandler lists the messages the service keeps (`?sessionId=` narrows it to one session). */
export function createListTracesHandler(listTraces: ListTracesPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'list-traces',
      method: 'GET',
      parse: async (request) => ({ sessionId: queryOf(request, 'sessionId') }),
      run: (input) => listTraces.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
