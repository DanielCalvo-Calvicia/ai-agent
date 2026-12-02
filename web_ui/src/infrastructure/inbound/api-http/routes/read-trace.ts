import type { ReadTracePort } from '@/application/public/trace';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// READ TRACE ROUTE
// =============================================================================

/** READ_TRACE_ROUTE declares where the read-trace handler is served (`/api/v1/traces/{id}`). */
export const READ_TRACE_ROUTE = { method: 'GET', path: '/api/v1/traces/{id}' } as const;

/** createReadTraceHandler reads the whole trace of one message and answers with its tree. */
export function createReadTraceHandler(readTrace: ReadTracePort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'read-trace',
      method: 'GET',
      parse: async (request) => {
        const [traceId, ...rest] = segmentsAfter(request, 'traces');
        return traceId === undefined || rest.length > 0 ? undefined : { traceId };
      },
      run: (input) => readTrace.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
