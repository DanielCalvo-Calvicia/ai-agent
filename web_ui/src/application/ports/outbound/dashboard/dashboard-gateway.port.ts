import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { PromptPreviewOutboundDTO } from '../../../dtos/dashboard/prompt-preview.outbound';
import type { SwitchStatusOutboundDTO } from '../../../dtos/dashboard/switch-status.outbound';
import type { ViewOutboundDTO } from '../../../dtos/dashboard/view.outbound';

// =============================================================================
// DASHBOARD GATEWAY PORT
// =============================================================================

/** DashboardGatewayPort calls the dashboard routes of the service (`/internal/dashboard/...`) and probes which groups exist; a 404 is ErrSwitchOff. */
export interface DashboardGatewayPort {
  readSwitches(): Promise<Result<SwitchStatusOutboundDTO, AppError>>;
  readView(view: string, name: string | undefined): Promise<Result<ViewOutboundDTO, AppError>>;
  previewPrompt(profile: string, step: string): Promise<Result<PromptPreviewOutboundDTO, AppError>>;
}
