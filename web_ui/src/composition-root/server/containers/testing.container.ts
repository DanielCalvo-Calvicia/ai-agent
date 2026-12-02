import { createTestingHandlers, type TestingRouteName } from '@/infrastructure/inbound/api-http/testing.handlers';
import type { RouteHandler } from '@/infrastructure/inbound/api-http/helpers/handler-options';
import { FetchAgentPublicGateway } from '@/infrastructure/outbound/testing/agent-public-gateway/fetch.adapter';
import { EndSessionService, SendMessageService, StartSessionService } from '@/application/public/testing';
import { createServerRuntime, respondWithSharedRuntime, type ServerOverrides, type ServerRuntime } from './server-runtime';

// =============================================================================
// TESTING SERVER CONTAINER
// =============================================================================

/** buildTestingContainer wires the three session use cases over the public routes of the service. */
export function buildTestingContainer(runtime: ServerRuntime): Record<TestingRouteName, RouteHandler> {
  const gateway = new FetchAgentPublicGateway(runtime.transport);
  return createTestingHandlers(
    {
      startSession: new StartSessionService(gateway, runtime.clock, runtime.logger),
      sendMessage: new SendMessageService(gateway, runtime.clock, runtime.ids, runtime.logger),
      endSession: new EndSessionService(gateway, runtime.clock, runtime.logger),
    },
    { logger: runtime.logger },
  );
}

/** createTestingServerContainer builds a runtime and the handlers (tests and tools). */
export function createTestingServerContainer(overrides: ServerOverrides = {}): Record<TestingRouteName, RouteHandler> {
  return buildTestingContainer(createServerRuntime(overrides));
}

/** handleTestingRequest is what the Next route files of the Testing API call. */
export function handleTestingRequest(route: TestingRouteName, request: Request): Promise<Response> {
  return respondWithSharedRuntime((runtime) => buildTestingContainer(runtime)[route](request));
}
