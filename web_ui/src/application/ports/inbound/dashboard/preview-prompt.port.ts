import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { PreviewPromptInboundDTO } from '../../../dtos/dashboard/preview-prompt.inbound';
import type { PromptPreviewOutboundDTO } from '../../../dtos/dashboard/prompt-preview.outbound';

// =============================================================================
// PREVIEW PROMPT PORT
// =============================================================================

/** PreviewPromptPort reads the final system prompt of a step of a profile. */
export interface PreviewPromptPort {
  execute(input: PreviewPromptInboundDTO): Promise<Result<PromptPreviewOutboundDTO, AppError>>;
}
