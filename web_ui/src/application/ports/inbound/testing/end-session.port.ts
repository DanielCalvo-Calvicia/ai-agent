import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { EndSessionInboundDTO } from '../../../dtos/testing/end-session.inbound';
import type { EndSessionOutboundDTO } from '../../../dtos/testing/end-session.outbound';

// =============================================================================
// END SESSION PORT
// =============================================================================

/** EndSessionPort ends a session of the service through its public route. */
export interface EndSessionPort {
  execute(input: EndSessionInboundDTO): Promise<Result<EndSessionOutboundDTO, AppError>>;
}
