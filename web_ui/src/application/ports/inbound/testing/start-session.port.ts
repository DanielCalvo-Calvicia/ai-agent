import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { StartSessionInboundDTO } from '../../../dtos/testing/start-session.inbound';
import type { StartSessionOutboundDTO } from '../../../dtos/testing/start-session.outbound';

// =============================================================================
// START SESSION PORT
// =============================================================================

/** StartSessionPort starts a session of the service through its public route. */
export interface StartSessionPort {
  execute(input: StartSessionInboundDTO): Promise<Result<StartSessionOutboundDTO, AppError>>;
}
