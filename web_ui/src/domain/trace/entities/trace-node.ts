import type { TraceNodeKind, TraceNodeStatus } from '../rules';

// =============================================================================
// TraceNode
// =============================================================================

/**
 * TraceNode is one place of the tree built from the events of a message (a step, or a call a step made).
 * A retry or a loop is the same step with one more child, never a second node of the step.
 */
export interface TraceNode {
  /** path is the node path of the node: `<step>`, or `<step>/<attempt>/model|tool/<n>` for a call. */
  readonly path: string;
  readonly kind: TraceNodeKind;
  /** name is the step name, the model that answered or the tool called. */
  readonly name: string;
  /** index is the position of a step in its flow, from 1; 0 for a call. */
  readonly index: number;
  readonly status: TraceNodeStatus;
  readonly attempt: number;
  readonly startedMs: number | undefined;
  readonly durationMs: number | undefined;
  /** retries and fallbacks count the model retries and model fallbacks of a call. */
  readonly retries: number;
  readonly fallbacks: number;
  readonly totalTokens: number | undefined;
  readonly costUsd: number | undefined;
  /** reads are the state fields a step declared it reads. */
  readonly reads: readonly string[];
  /** wrote are the state fields a step added or changed. */
  readonly wrote: readonly string[];
  /** note is the reason a step was skipped or failed, when the events give one. */
  readonly note: string | undefined;
  /** highlighted is true for the node where the flow stopped. */
  readonly highlighted: boolean;
  readonly events: readonly { readonly seq: number; readonly type: string }[];
  readonly children: readonly TraceNode[];
}
