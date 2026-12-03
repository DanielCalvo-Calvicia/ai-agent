import type { TraceNode } from './trace-node';

// =============================================================================
// TraceTree
// =============================================================================

/** TraceTree is a whole message as the page shows it, built from its events by buildTraceTree. */
export interface TraceTree {
  readonly traceId: string | undefined;
  readonly profile: string | undefined;
  readonly flow: string | undefined;
  readonly snapshotVersion: number | undefined;
  readonly profileHash: string | undefined;
  readonly resumed: boolean;
  /** request is the request the client sent, without its token, as the first event carries it. */
  readonly request: unknown;
  /** response is the answer the message produced, once it was built. */
  readonly response: unknown;
  readonly steps: readonly TraceNode[];
  /** status: `running` until the message ends; then `completed`, `stopped` (paused or refused) or `failed`. */
  readonly status: 'running' | 'completed' | 'stopped' | 'failed';
  readonly ended: boolean;
  /** stop says where and why the flow stopped, when it did. */
  readonly stop: { readonly kind: string; readonly reason: string; readonly step: string | undefined } | undefined;
  readonly durationMs: number | undefined;
  readonly totalTokens: number | undefined;
  readonly costUsd: number | undefined;
  readonly modelCalls: number | undefined;
  /** truncated is true when the service cut the trace because it got too long. */
  readonly truncated: boolean;
  /** lastSeq is the highest sequence number seen: a live reader asks for the events after it. */
  readonly lastSeq: number;
}
