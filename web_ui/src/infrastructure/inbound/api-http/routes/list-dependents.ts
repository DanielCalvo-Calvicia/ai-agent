import type { ListDependentsPort } from '@/application/public/definitions';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// LIST DEPENDENTS ROUTE
// =============================================================================

/** LIST_DEPENDENTS_ROUTE declares where the list-dependents handler is served. */
export const LIST_DEPENDENTS_ROUTE = { method: 'GET', path: '/api/v1/definitions/{pack}/{kind}/{name}/dependents' } as const;

/** createListDependentsHandler lists what uses a definition. */
export function createListDependentsHandler(listDependents: ListDependentsPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'list-dependents',
      method: 'GET',
      parse: async (request) => {
        const [pack, kind, name, tail, ...rest] = segmentsAfter(request, 'definitions');
        return pack === undefined || kind === undefined || name === undefined || tail !== 'dependents' || rest.length > 0 ? undefined : { pack, kind, name };
      },
      run: (input) => listDependents.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
