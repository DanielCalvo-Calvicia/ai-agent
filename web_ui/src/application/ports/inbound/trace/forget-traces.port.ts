import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { ForgetTracesInboundDTO } from '../../../dtos/trace/forget-traces.inbound';
import type { ForgetTracesOutboundDTO } from '../../../dtos/trace/forget-traces.outbound';

// =============================================================================
// FORGET TRACES PORT
// =============================================================================

/** ForgetTracesPort makes the service forget one trace or all of them. */
export interface ForgetTracesPort {
  execute(input: ForgetTracesInboundDTO): Promise<Result<ForgetTracesOutboundDTO, AppError>>;
}
