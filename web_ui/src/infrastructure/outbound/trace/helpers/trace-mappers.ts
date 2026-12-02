import type { TraceEventOutboundDTO } from '@/application/public/trace';
import type { z } from 'zod';
import type { agentTraceEventSchema } from '@/contracts/agent/trace.contract';

// =============================================================================
// TRACE MAPPERS
// =============================================================================

/** toEventDto turns an event of the service (snake_case) into the event the application knows. */
export function toEventDto(event: z.infer<typeof agentTraceEventSchema>): TraceEventOutboundDTO {
  return {
    traceId: event.trace_id,
    seq: event.seq,
    tMs: event.t_ms,
    type: event.type,
    step: event.step,
    attempt: event.attempt,
    node: event.node,
    data: event.data,
  };
}
