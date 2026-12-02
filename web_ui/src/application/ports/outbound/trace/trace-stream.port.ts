import type { TraceStreamListenerOutboundDTO } from '../../../dtos/trace/trace-stream-listener.outbound';

// =============================================================================
// TRACE STREAM PORT
// =============================================================================

/** TraceStreamPort opens the live stream of the events of one message. */
export interface TraceStreamPort {
  /** open starts delivering the events after afterSeq to the listener and returns the function that closes the stream. */
  open(traceId: string, afterSeq: number, listener: TraceStreamListenerOutboundDTO): () => void;
}
