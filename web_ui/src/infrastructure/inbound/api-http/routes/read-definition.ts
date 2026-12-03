import type { ReadDefinitionPort } from '@/application/public/definitions';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// READ DEFINITION ROUTE
// =============================================================================

/** READ_DEFINITION_ROUTE declares where the read-definition handler is served (`/api/v1/definitions/{kind}/{name}`). */
export const READ_DEFINITION_ROUTE = { method: 'GET', path: '/api/v1/definitions/{kind}/{name}' } as const;

/** createReadDefinitionHandler reads a definition as the service stores it. */
export function createReadDefinitionHandler(readDefinition: ReadDefinitionPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'read-definition',
      method: 'GET',
      parse: async (request) => {
        const [kind, name, ...rest] = segmentsAfter(request, 'definitions');
        return kind === undefined || name === undefined || rest.length > 0 ? undefined : { kind, name };
      },
      run: (input) => readDefinition.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
