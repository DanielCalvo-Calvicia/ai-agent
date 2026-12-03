import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err } from '../../../domain/base/result';
import type { TraceListInboundDTO } from '../../dtos/trace/trace-list.inbound';
import type { TraceListOutboundDTO } from '../../dtos/trace/trace-list.outbound';
import { ErrListTracesFailed } from '../../errors/trace';
import type { ListTracesPort } from '../../ports/inbound/trace/list-traces.port';
import type { TraceGatewayPort } from '../../ports/outbound/trace/trace-gateway.port';

// =============================================================================
// LIST TRACES SERVICE
// =============================================================================

/** ListTracesService lists the messages the service keeps. */
export class ListTracesService implements ListTracesPort {
  constructor(private readonly gateway: TraceGatewayPort) {}

  async execute(input: TraceListInboundDTO): Promise<Result<TraceListOutboundDTO, AppError>> {
    const listed = await this.gateway.listTraces(input.sessionId);
    if (!listed.ok) return err(joinErrors(ErrListTracesFailed, listed.error));
    return listed;
  }
}
