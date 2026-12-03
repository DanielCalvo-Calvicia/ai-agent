import type { TraceEventOutboundDTO } from './trace-event.outbound';

// =============================================================================
// Trace Events
// =============================================================================

/** TraceEventsOutboundDTO is a batch of events of one message, with whether the message ended and the highest sequence number sent. */
export interface TraceEventsOutboundDTO {
  readonly events: readonly TraceEventOutboundDTO[];
  readonly ended: boolean;
  readonly lastSeq: number;
}
