import type { RemoveTaggedDefinitionPort } from '@/application/public/definitions';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// REMOVE TAGGED DEFINITION ROUTE
// =============================================================================

/** REMOVE_TAGGED_DEFINITION_ROUTE declares where the remove handler is served (`DELETE /api/v1/definitions/{pack}/{kind}/{name}`). */
export const REMOVE_TAGGED_DEFINITION_ROUTE = { method: 'DELETE', path: '/api/v1/definitions/{pack}/{kind}/{name}' } as const;

/** createRemoveTaggedDefinitionHandler removes a version made on the page; the use case refuses a name with no tag. */
export function createRemoveTaggedDefinitionHandler(removeTagged: RemoveTaggedDefinitionPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'remove-tagged-definition',
      method: 'DELETE',
      parse: async (request) => {
        const [pack, kind, name, ...rest] = segmentsAfter(request, 'definitions');
        return pack === undefined || kind === undefined || name === undefined || rest.length > 0 ? undefined : { pack, kind, name };
      },
      run: (input) => removeTagged.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
