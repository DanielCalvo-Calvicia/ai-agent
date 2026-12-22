import { ConsoleLogger } from '@/infrastructure/outbound/_shared/runtime/console-logger.adapter';
import { UuidIdGenerator } from '@/infrastructure/outbound/_shared/runtime/uuid-id-generator.adapter';
import { DefinitionFormScreenService, type DefinitionFormScreenPort, type ListDefinitionNamesPort, type ReadDefinitionPort } from '@/application/public/definitions';
import { ViewScreenService, type ViewScreenPort, type PreviewPromptPort, type ReadSwitchStatusPort, type ReadViewPort } from '@/application/public/dashboard';
import { FollowTraceService, type FollowTracePort, type ForgetTracesPort, type ListTracesPort, type ReadTracePort } from '@/application/public/trace';
import { TestingScreenService, type TestingScreenPort } from '@/application/public/testing';
import { readPublicEnv, type PublicEnv } from '../config/env.public';
import { newApiClients, type ApiClientOverrides } from '../dependencies/api-client.dependencies';

// =============================================================================
// BROWSER CONTAINER
// =============================================================================

/** BrowserControllers are what the screens of the two menus are given: screen services that expose observable state, and use cases. */
export interface BrowserControllers {
  readonly testing: TestingScreenPort;
  /** follower follows the live events of the message the Testing screen sent. */
  readonly follower: FollowTracePort;
  readonly traces: { readonly list: ListTracesPort; readonly read: ReadTracePort; readonly forget: ForgetTracesPort };
  readonly dashboard: { readonly switches: ReadSwitchStatusPort; readonly view: ViewScreenPort; readonly preview: PreviewPromptPort };
  /** packs reads the Dashboard's `profiles` view, where the packs of the service are found. */
  readonly definitions: { readonly form: DefinitionFormScreenPort; readonly names: ListDefinitionNamesPort; readonly read: ReadDefinitionPort; readonly packs: ReadViewPort };
}

/** BrowserOverrides replace the real parts in tests. */
export interface BrowserOverrides extends ApiClientOverrides {
  readonly env?: PublicEnv;
}

/** createBrowserContainer wires the clients, the live stream and the screen services of the browser. */
export function createBrowserContainer(overrides: BrowserOverrides = {}): BrowserControllers {
  const env = overrides.env ?? readPublicEnv();
  const clients = newApiClients(env.apiBaseUrl, overrides);
  const logger = new ConsoleLogger();
  const ids = new UuidIdGenerator();
  const follower = new FollowTraceService(clients.traceStream, logger);
  return {
    testing: new TestingScreenService(clients.startSession, clients.sendMessage, clients.endSession, follower, clients.readView, ids, logger),
    follower,
    traces: { list: clients.listTraces, read: clients.readTrace, forget: clients.forgetTraces },
    dashboard: { switches: clients.readSwitchStatus, view: new ViewScreenService(clients.readView), preview: clients.previewPrompt },
    definitions: {
      form: new DefinitionFormScreenService(clients.readDefinition, clients.listDependents, clients.createTagged, clients.removeTagged, clients.listDefinitionNames),
      names: clients.listDefinitionNames,
      read: clients.readDefinition,
      packs: clients.readView,
    },
  };
}
