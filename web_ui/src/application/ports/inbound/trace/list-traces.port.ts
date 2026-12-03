import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { TraceListInboundDTO } from '../../../dtos/trace/trace-list.inbound';
import type { TraceListOutboundDTO } from '../../../dtos/trace/trace-list.outbound';

// =============================================================================
// LIST TRACES PORT
// =============================================================================

/** ListTracesPort lists the messages the service keeps. */
export interface ListTracesPort {
  execute(input: TraceListInboundDTO): Promise<Result<TraceListOutboundDTO, AppError>>;
}
