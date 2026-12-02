import { createDefinitionsHandlers, type DefinitionsRouteName } from '@/infrastructure/inbound/api-http/definitions.handlers';
import type { RouteHandler } from '@/infrastructure/inbound/api-http/helpers/handler-options';
import { FetchDefinitionsGateway } from '@/infrastructure/outbound/definitions/definitions-gateway/fetch.adapter';
import {
  CreateTaggedDefinitionService,
  ListDefinitionNamesService,
  ListDependentsService,
  ReadDefinitionService,
  RemoveTaggedDefinitionService,
} from '@/application/public/definitions';
import { createServerRuntime, respondWithSharedRuntime, type ServerOverrides, type ServerRuntime } from './server-runtime';

// =============================================================================
// DEFINITIONS SERVER CONTAINER
// =============================================================================

/** buildDefinitionsContainer wires the definitions use cases over the admin routes of the service. */
export function buildDefinitionsContainer(runtime: ServerRuntime): Record<DefinitionsRouteName, RouteHandler> {
  const gateway = new FetchDefinitionsGateway(runtime.transport, runtime.bearer);
  return createDefinitionsHandlers(
    {
      listNames: new ListDefinitionNamesService(gateway),
      readDefinition: new ReadDefinitionService(gateway),
      listDependents: new ListDependentsService(gateway),
      createTagged: new CreateTaggedDefinitionService(gateway, runtime.logger),
      removeTagged: new RemoveTaggedDefinitionService(gateway),
    },
    { logger: runtime.logger },
  );
}

/** createDefinitionsServerContainer builds a runtime and the handlers (tests and tools). */
export function createDefinitionsServerContainer(overrides: ServerOverrides = {}): Record<DefinitionsRouteName, RouteHandler> {
  return buildDefinitionsContainer(createServerRuntime(overrides));
}

/** handleDefinitionsRequest is what the Next route files of the definitions API call. */
export function handleDefinitionsRequest(route: DefinitionsRouteName, request: Request): Promise<Response> {
  return respondWithSharedRuntime((runtime) => buildDefinitionsContainer(runtime)[route](request));
}
