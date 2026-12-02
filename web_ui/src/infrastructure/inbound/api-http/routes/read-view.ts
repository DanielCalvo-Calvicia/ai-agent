import type { ReadViewPort } from '@/application/public/dashboard';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { queryOf, segmentsAfter } from '../helpers/path-params';

// =============================================================================
// READ VIEW ROUTE
// =============================================================================

/** READ_VIEW_ROUTE declares where the read-view handler is served (`/api/v1/dashboard/{view}`, `?name=` for an entry). */
export const READ_VIEW_ROUTE = { method: 'GET', path: '/api/v1/dashboard/{view}' } as const;

/** createReadViewHandler reads one view of the service; the view must be one of the closed list. */
export function createReadViewHandler(readView: ReadViewPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'read-view',
      method: 'GET',
      parse: async (request) => {
        const [view, ...rest] = segmentsAfter(request, 'dashboard');
        return view === undefined || rest.length > 0 ? undefined : { view, name: queryOf(request, 'name') };
      },
      run: (input) => readView.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
