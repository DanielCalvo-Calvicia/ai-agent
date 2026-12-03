import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { ReadTraceInboundDTO } from '../../../dtos/trace/read-trace.inbound';
import type { ReadTraceOutboundDTO } from '../../../dtos/trace/read-trace.outbound';

// =============================================================================
// READ TRACE PORT
// =============================================================================

/** ReadTracePort reads the whole trace of one message and builds its tree. */
export interface ReadTracePort {
  execute(input: ReadTraceInboundDTO): Promise<Result<ReadTraceOutboundDTO, AppError>>;
}
