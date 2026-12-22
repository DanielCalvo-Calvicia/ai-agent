// =============================================================================
// DASHBOARD MODULE PUBLIC SURFACE
// =============================================================================
// The only path other modules, adapters, the composition roots and entry points may import from.
// The read-only views of the service and which internal groups exist.

// Domain
export { ErrPromptSelectionInvalid, ErrViewNameInvalid } from '../../domain/dashboard/errors';
export { VIEW_NAMES, VIEWS_WITH_ENTRIES, type ViewNameValue } from '../../domain/dashboard/rules';
export { type ViewName, newViewName } from '../../domain/dashboard/value-objects/view-name';
export { type PromptSelection, newPromptSelection } from '../../domain/dashboard/value-objects/prompt-selection';

// Application: mappers (what a screen reads out of a view)
export { packsOf } from '../mappers/dashboard/packs.mapper';

// Application: errors
export {
  ErrReadViewFailed,
  ErrPreviewPromptFailed,
  ErrReadSwitchesFailed,
} from '../errors/dashboard';

// Application: DTOs
export type { PreviewPromptInboundDTO } from '../dtos/dashboard/preview-prompt.inbound';
export type { ReadViewInboundDTO } from '../dtos/dashboard/read-view.inbound';
export type { PromptPreviewOutboundDTO } from '../dtos/dashboard/prompt-preview.outbound';
export type { SwitchStatusOutboundDTO } from '../dtos/dashboard/switch-status.outbound';
export type { ViewOutboundDTO } from '../dtos/dashboard/view.outbound';
export type { ViewScreenStateOutboundDTO } from '../dtos/dashboard/view-screen-state.outbound';

// Application: ports
export type { PreviewPromptPort } from '../ports/inbound/dashboard/preview-prompt.port';
export type { ReadSwitchStatusPort } from '../ports/inbound/dashboard/read-switch-status.port';
export type { ReadViewPort } from '../ports/inbound/dashboard/read-view.port';
export type { ViewScreenPort } from '../ports/inbound/dashboard/view-screen.port';
export type { DashboardGatewayPort } from '../ports/outbound/dashboard/dashboard-gateway.port';

// Application: services (the composition roots build them)
export { PreviewPromptService } from '../services/dashboard/preview-prompt.service';
export { ReadSwitchStatusService } from '../services/dashboard/read-switch-status.service';
export { ReadViewService } from '../services/dashboard/read-view.service';
export { ViewScreenService } from '../services/dashboard/view-screen.service';
