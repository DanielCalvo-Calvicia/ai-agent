import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import { newPromptSelection } from '../../../domain/dashboard/value-objects/prompt-selection';
import type { PreviewPromptInboundDTO } from '../../dtos/dashboard/preview-prompt.inbound';
import type { PromptPreviewOutboundDTO } from '../../dtos/dashboard/prompt-preview.outbound';
import { ErrPreviewPromptFailed } from '../../errors/dashboard';
import type { PreviewPromptPort } from '../../ports/inbound/dashboard/preview-prompt.port';
import type { DashboardGatewayPort } from '../../ports/outbound/dashboard/dashboard-gateway.port';

// =============================================================================
// PREVIEW PROMPT SERVICE
// =============================================================================

/** PreviewPromptService reads the final system prompt of a step of a profile. It holds no user data. */
export class PreviewPromptService implements PreviewPromptPort {
  constructor(private readonly gateway: DashboardGatewayPort) {}

  async execute(input: PreviewPromptInboundDTO): Promise<Result<PromptPreviewOutboundDTO, AppError>> {
    const selection = newPromptSelection(input.profile, input.step);
    if (!selection.ok) return err(selection.error);
    const preview = await this.gateway.previewPrompt(selection.value.profile, selection.value.step);
    if (!preview.ok) return err(joinErrors(ErrPreviewPromptFailed, preview.error));
    return preview;
  }
}
