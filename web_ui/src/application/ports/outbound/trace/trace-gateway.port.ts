import type { AppError } from '../../../../domain/base/app-error';
import type { Result } from '../../../../domain/base/result';
import type { ForgetTracesOutboundDTO } from '../../../dtos/trace/forget-traces.outbound';
import type { TraceEventsOutboundDTO } from '../../../dtos/trace/trace-events.outbound';
import type { TraceListOutboundDTO } from '../../../dtos/trace/trace-list.outbound';

// =============================================================================
// TRACE GATEWAY PORT
// =============================================================================

/** TraceGatewayPort calls the trace routes of the service (`/internal/traces`); a 404 is ErrSwitchOff. */
export interface TraceGatewayPort {
  listTraces(sessionId: string | undefined): Promise<Result<TraceListOutboundDTO, AppError>>;
  /** readTrace returns the events with a sequence number above afterSeq. */
  readTrace(traceId: string, afterSeq: number): Promise<Result<TraceEventsOutboundDTO, AppError>>;
  /** forgetTraces forgets one trace, or all of them when there is no id. */
  forgetTraces(traceId: string | undefined): Promise<Result<ForgetTracesOutboundDTO, AppError>>;
}
