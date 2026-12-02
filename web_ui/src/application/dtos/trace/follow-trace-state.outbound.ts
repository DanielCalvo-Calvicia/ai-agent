import type { TraceEvent } from '../../../domain/trace/entities/trace-event';
import type { TraceTree } from '../../../domain/trace/entities/trace-tree';

// =============================================================================
// Follow Trace State
// =============================================================================

/** FollowTraceStateOutboundDTO is what the page shows of the message it follows. */
export interface FollowTraceStateOutboundDTO {
  readonly traceId: string | undefined;
  /** status: `idle` (none followed), `waiting` (open, no event yet), `following`, `ended`, `lost` (the service forgot it) or `failed`. */
  readonly status: 'idle' | 'waiting' | 'following' | 'ended' | 'lost' | 'failed';
  readonly tree: TraceTree | undefined;
  /** events are the events seen so far, in order: what a node of the tree shows as its input, prompt, answer and state diff. */
  readonly events: readonly TraceEvent[];
  readonly errorCode: string | undefined;
}
