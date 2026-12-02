import type { Observable } from '../../../../domain/base/observable';
import type { FollowTraceStateOutboundDTO } from '../../../dtos/trace/follow-trace-state.outbound';

// =============================================================================
// FOLLOW TRACE PORT
// =============================================================================

/** FollowTracePort follows the live events of one message; the state grows event by event. */
export interface FollowTracePort extends Observable<FollowTraceStateOutboundDTO> {
  /** follow opens the stream of a message (closing the one before it). Call it before the message is sent. */
  follow(traceId: string): void;
  /** retry opens the stream again after the last event seen. */
  retry(): void;
  /** stop closes the stream and forgets what was followed. */
  stop(): void;
}
