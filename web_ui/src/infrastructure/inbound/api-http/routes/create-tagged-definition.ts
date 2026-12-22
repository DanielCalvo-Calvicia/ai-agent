import type { JsonValue } from '@/domain/base/json-value';
import { createTaggedRequestSchema } from '@/contracts/api/v1/definitions/definitions.contract';
import type { CreateTaggedDefinitionPort } from '@/application/public/definitions';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { readJsonBody } from '../helpers/read-json-body';
import { segmentsAfter } from '../helpers/path-params';

// =============================================================================
// CREATE TAGGED DEFINITION ROUTE
// =============================================================================

/** CREATE_TAGGED_DEFINITION_ROUTE declares where the create handler is served (`POST /api/v1/definitions/{pack}/{kind}`). */
export const CREATE_TAGGED_DEFINITION_ROUTE = { method: 'POST', path: '/api/v1/definitions/{pack}/{kind}' } as const;

/**
 * createCreateTaggedDefinitionHandler makes a new tagged version of a definition (and, if asked, of what uses it).
 * It never overwrites: the service itself refuses a name that exists. The tag is the one the user typed.
 */
export function createCreateTaggedDefinitionHandler(createTagged: CreateTaggedDefinitionPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'create-tagged-definition',
      method: 'POST',
      parse: async (request) => {
        const [pack, kind, ...rest] = segmentsAfter(request, 'definitions');
        const body = createTaggedRequestSchema.safeParse(await readJsonBody(request));
        return pack === undefined || kind === undefined || rest.length > 0 || !body.success ? undefined : { pack, kind, ...body.data, content: body.data.content as JsonValue | undefined };
      },
      run: (input) => createTagged.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
