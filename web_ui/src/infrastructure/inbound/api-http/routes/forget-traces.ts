import { TRACES_PATH } from '@/contracts/api/v1/traces/traces.contract';
import type { ForgetTracesPort } from '@/application/public/trace';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';

// =============================================================================
// FORGET TRACES ROUTE
// =============================================================================

/** FORGET_TRACES_ROUTE declares where the forget-all handler is served. */
export const FORGET_TRACES_ROUTE = { method: 'DELETE', path: TRACES_PATH } as const;

/** createForgetTracesHandler makes the service forget every trace. */
export function createForgetTracesHandler(forgetTraces: ForgetTracesPort, options: HandlerOptions) {
  return defineRoute({ name: 'forget-traces', method: 'DELETE', parse: async () => ({}), run: (input) => forgetTraces.execute(input), toBody: (value) => value }, options);
}
