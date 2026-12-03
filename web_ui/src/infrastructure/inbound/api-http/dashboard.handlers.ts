import type { PreviewPromptPort, ReadSwitchStatusPort, ReadViewPort } from '@/application/public/dashboard';
import type { HandlerOptions, RouteHandler } from './helpers/handler-options';
import { createPreviewPromptHandler, PREVIEW_PROMPT_ROUTE } from './routes/preview-prompt';
import { createReadViewHandler, READ_VIEW_ROUTE } from './routes/read-view';
import { createSwitchesHandler, SWITCHES_ROUTE } from './routes/switches';

// =============================================================================
// DASHBOARD HANDLERS: which routes exist
// =============================================================================

/** DASHBOARD_ROUTES is the complete list of the dashboard routes (and the switch status, which every menu uses). */
export const DASHBOARD_ROUTES = { switches: SWITCHES_ROUTE, readView: READ_VIEW_ROUTE, previewPrompt: PREVIEW_PROMPT_ROUTE } as const;

/** DashboardRouteName names one of them. */
export type DashboardRouteName = keyof typeof DASHBOARD_ROUTES;

/** DashboardPorts are the inbound ports the handlers call. */
export interface DashboardPorts {
  readonly readSwitchStatus: ReadSwitchStatusPort;
  readonly readView: ReadViewPort;
  readonly previewPrompt: PreviewPromptPort;
}

/** createDashboardHandlers builds one Web-standard handler per route. */
export function createDashboardHandlers(ports: DashboardPorts, options: HandlerOptions): Record<DashboardRouteName, RouteHandler> {
  return {
    switches: createSwitchesHandler(ports.readSwitchStatus, options),
    readView: createReadViewHandler(ports.readView, options),
    previewPrompt: createPreviewPromptHandler(ports.previewPrompt, options),
  };
}
