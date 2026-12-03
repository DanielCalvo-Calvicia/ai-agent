import type { TraceEventOutboundDTO } from './trace-event.outbound';

// =============================================================================
// Trace Stream Listener
// =============================================================================

/** TraceStreamListenerOutboundDTO is what a live stream calls: an event, the end of the message, the loss of the message, or a failure. */
export interface TraceStreamListenerOutboundDTO {
  onEvent(event: TraceEventOutboundDTO): void;
  onEnd(): void;
  onLost(): void;
  /** onFailure gets the code of the failure (never a message from the service). */
  onFailure(code: string): void;
}
