import type { ForgetTracesPort } from '@/application/public/trace';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// FORGET TRACE ROUTE
// =============================================================================

/** FORGET_TRACE_ROUTE declares where the forget-one handler is served (`/api/v1/traces/{id}`). */
export const FORGET_TRACE_ROUTE = { method: 'DELETE', path: '/api/v1/traces/{id}' } as const;

/** createForgetTraceHandler makes the service forget the trace of one message. */
export function createForgetTraceHandler(forgetTraces: ForgetTracesPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'forget-trace',
      method: 'DELETE',
      parse: async (request) => {
        const [traceId, ...rest] = segmentsAfter(request, 'traces');
        return traceId === undefined || rest.length > 0 ? undefined : { traceId };
      },
      run: (input) => forgetTraces.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
