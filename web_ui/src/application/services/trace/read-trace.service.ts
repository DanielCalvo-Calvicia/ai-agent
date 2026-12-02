import { type AppError, joinErrors } from '../../../domain/base/app-error';
import { type Result, err, ok } from '../../../domain/base/result';
import type { TraceEvent } from '../../../domain/trace/entities/trace-event';
import { buildTraceTree } from '../../../domain/trace/operations/build-trace-tree';
import { newTraceId } from '../../../domain/trace/value-objects/trace-id';
import type { ReadTraceInboundDTO } from '../../dtos/trace/read-trace.inbound';
import type { ReadTraceOutboundDTO } from '../../dtos/trace/read-trace.outbound';
import { ErrReadTraceFailed } from '../../errors/trace';
import { toTraceEvent } from '../../mappers/trace/trace-event.mapper';
import type { ReadTracePort } from '../../ports/inbound/trace/read-trace.port';
import type { TraceGatewayPort } from '../../ports/outbound/trace/trace-gateway.port';

// =============================================================================
// READ TRACE SERVICE
// =============================================================================

/** ReadTraceService reads all the events of a message and builds its tree: the same tree a live reader ends with. */
export class ReadTraceService implements ReadTracePort {
  constructor(private readonly gateway: TraceGatewayPort) {}

  async execute(input: ReadTraceInboundDTO): Promise<Result<ReadTraceOutboundDTO, AppError>> {
    const traceId = newTraceId(input.traceId);
    if (!traceId.ok) return err(traceId.error);
    const read = await this.gateway.readTrace(traceId.value, 0);
    if (!read.ok) return err(joinErrors(ErrReadTraceFailed, read.error));
    const events: TraceEvent[] = [];
    for (const raw of read.value.events) {
      const event = toTraceEvent(raw);
      if (!event.ok) return err(joinErrors(ErrReadTraceFailed, event.error));
      events.push(event.value);
    }
    return ok({ tree: buildTraceTree(events), events });
  }
}
