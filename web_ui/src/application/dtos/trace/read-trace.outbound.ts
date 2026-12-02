import type { TraceEvent } from '../../../domain/trace/entities/trace-event';
import type { TraceTree } from '../../../domain/trace/entities/trace-tree';

// =============================================================================
// Read Trace
// =============================================================================

/** ReadTraceOutboundDTO is a message that was read whole: its tree, built from all its events, and the events themselves (a node of the tree names its events by sequence number). */
export interface ReadTraceOutboundDTO {
  readonly tree: TraceTree;
  readonly events: readonly TraceEvent[];
}
