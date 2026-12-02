import { createDashboardHandlers, type DashboardRouteName } from '@/infrastructure/inbound/api-http/dashboard.handlers';
import type { RouteHandler } from '@/infrastructure/inbound/api-http/helpers/handler-options';
import { FetchDashboardGateway } from '@/infrastructure/outbound/dashboard/dashboard-gateway/fetch.adapter';
import { PreviewPromptService, ReadSwitchStatusService, ReadViewService } from '@/application/public/dashboard';
import { createServerRuntime, respondWithSharedRuntime, type ServerOverrides, type ServerRuntime } from './server-runtime';

// =============================================================================
// DASHBOARD SERVER CONTAINER
// =============================================================================

/** buildDashboardContainer wires the dashboard use cases and the switch status over the routes of the service. */
export function buildDashboardContainer(runtime: ServerRuntime): Record<DashboardRouteName, RouteHandler> {
  const gateway = new FetchDashboardGateway(runtime.env.agentBaseUrl, runtime.transport, runtime.bearer);
  return createDashboardHandlers(
    {
      readSwitchStatus: new ReadSwitchStatusService(gateway),
      readView: new ReadViewService(gateway),
      previewPrompt: new PreviewPromptService(gateway),
    },
    { logger: runtime.logger },
  );
}

/** createDashboardServerContainer builds a runtime and the handlers (tests and tools). */
export function createDashboardServerContainer(overrides: ServerOverrides = {}): Record<DashboardRouteName, RouteHandler> {
  return buildDashboardContainer(createServerRuntime(overrides));
}

/** handleDashboardRequest is what the Next route files of the Dashboard API call. */
export function handleDashboardRequest(route: DashboardRouteName, request: Request): Promise<Response> {
  return respondWithSharedRuntime((runtime) => buildDashboardContainer(runtime)[route](request));
}
