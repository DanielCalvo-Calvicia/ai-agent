import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { SwitchStatusOutboundDTO } from '../../../dtos/dashboard/switch-status.outbound';

// =============================================================================
// READ SWITCH STATUS PORT
// =============================================================================

/** ReadSwitchStatusPort finds out which internal groups of the service exist. */
export interface ReadSwitchStatusPort {
  execute(): Promise<Result<SwitchStatusOutboundDTO, AppError>>;
}
