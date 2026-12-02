import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { ReadViewInboundDTO } from '../../../dtos/dashboard/read-view.inbound';
import type { ViewOutboundDTO } from '../../../dtos/dashboard/view.outbound';

// =============================================================================
// READ VIEW PORT
// =============================================================================

/** ReadViewPort reads one view of the service: one use case over the closed list of view names. */
export interface ReadViewPort {
  execute(input: ReadViewInboundDTO): Promise<Result<ViewOutboundDTO, AppError>>;
}
