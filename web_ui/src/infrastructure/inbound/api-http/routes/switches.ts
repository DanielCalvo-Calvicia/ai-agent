import { SWITCHES_PATH } from '@/contracts/api/v1/switches.contract';
import type { ReadSwitchStatusPort } from '@/application/public/dashboard';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';

// =============================================================================
// SWITCHES ROUTE
// =============================================================================

/** SWITCHES_ROUTE declares where the switch-status handler is served. */
export const SWITCHES_ROUTE = { method: 'GET', path: SWITCHES_PATH } as const;

/** createSwitchesHandler says which internal groups of the service exist, so each menu can say "unavailable" instead of breaking. */
export function createSwitchesHandler(readSwitchStatus: ReadSwitchStatusPort, options: HandlerOptions) {
  return defineRoute({ name: 'switches', method: 'GET', parse: async () => ({}), run: () => readSwitchStatus.execute(), toBody: (value) => value }, options);
}
