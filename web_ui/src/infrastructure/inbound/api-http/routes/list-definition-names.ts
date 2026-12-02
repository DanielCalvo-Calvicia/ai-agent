import type { ListDefinitionNamesPort } from '@/application/public/definitions';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// LIST DEFINITION NAMES ROUTE
// =============================================================================

/** LIST_DEFINITION_NAMES_ROUTE declares where the list-names handler is served (`/api/v1/definitions/{kind}`). */
export const LIST_DEFINITION_NAMES_ROUTE = { method: 'GET', path: '/api/v1/definitions/{kind}' } as const;

/** createListDefinitionNamesHandler lists the names of one kind of definition. */
export function createListDefinitionNamesHandler(listNames: ListDefinitionNamesPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'list-definition-names',
      method: 'GET',
      parse: async (request) => {
        const [kind, ...rest] = segmentsAfter(request, 'definitions');
        return kind === undefined || rest.length > 0 ? undefined : { kind };
      },
      run: (input) => listNames.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
