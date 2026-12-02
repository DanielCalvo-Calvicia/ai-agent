import type {
  CreateTaggedDefinitionPort,
  ListDefinitionNamesPort,
  ListDependentsPort,
  ReadDefinitionPort,
  RemoveTaggedDefinitionPort,
} from '@/application/public/definitions';
import type { HandlerOptions, RouteHandler } from './helpers/handler-options';
import { createCreateTaggedDefinitionHandler, CREATE_TAGGED_DEFINITION_ROUTE } from './routes/create-tagged-definition';
import { createListDefinitionNamesHandler, LIST_DEFINITION_NAMES_ROUTE } from './routes/list-definition-names';
import { createListDependentsHandler, LIST_DEPENDENTS_ROUTE } from './routes/list-dependents';
import { createReadDefinitionHandler, READ_DEFINITION_ROUTE } from './routes/read-definition';
import { createRemoveTaggedDefinitionHandler, REMOVE_TAGGED_DEFINITION_ROUTE } from './routes/remove-tagged-definition';

// =============================================================================
// DEFINITIONS HANDLERS: which routes exist
// =============================================================================

/** DEFINITIONS_ROUTES is the complete list of the definitions routes. */
export const DEFINITIONS_ROUTES = {
  listNames: LIST_DEFINITION_NAMES_ROUTE,
  readDefinition: READ_DEFINITION_ROUTE,
  listDependents: LIST_DEPENDENTS_ROUTE,
  createTagged: CREATE_TAGGED_DEFINITION_ROUTE,
  removeTagged: REMOVE_TAGGED_DEFINITION_ROUTE,
} as const;

/** DefinitionsRouteName names one of them. */
export type DefinitionsRouteName = keyof typeof DEFINITIONS_ROUTES;

/** DefinitionsPorts are the inbound ports the handlers call. */
export interface DefinitionsPorts {
  readonly listNames: ListDefinitionNamesPort;
  readonly readDefinition: ReadDefinitionPort;
  readonly listDependents: ListDependentsPort;
  readonly createTagged: CreateTaggedDefinitionPort;
  readonly removeTagged: RemoveTaggedDefinitionPort;
}

/** createDefinitionsHandlers builds one Web-standard handler per route. */
export function createDefinitionsHandlers(ports: DefinitionsPorts, options: HandlerOptions): Record<DefinitionsRouteName, RouteHandler> {
  return {
    listNames: createListDefinitionNamesHandler(ports.listNames, options),
    readDefinition: createReadDefinitionHandler(ports.readDefinition, options),
    listDependents: createListDependentsHandler(ports.listDependents, options),
    createTagged: createCreateTaggedDefinitionHandler(ports.createTagged, options),
    removeTagged: createRemoveTaggedDefinitionHandler(ports.removeTagged, options),
  };
}
