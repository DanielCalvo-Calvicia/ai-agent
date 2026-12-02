import '../zod-setup';
import { z } from 'zod';

// =============================================================================
// TRACES CONTRACT
// =============================================================================

/** TRACES_PATH is the route of the list (`?sessionId=`) and of the forget-all (DELETE). */
export const TRACES_PATH = '/api/v1/traces';

/** traceEventsPath is the route of one message (GET: its tree, DELETE: forget it). */
export function traceEventsPath(traceId: string): string {
  return `/api/v1/traces/${encodeURIComponent(traceId)}`;
}

/** traceStreamPath is the route of the live events of one message (server-sent events). */
export function traceStreamPath(traceId: string, afterSeq: number): string {
  return `/api/v1/traces/${encodeURIComponent(traceId)}/stream?after=${afterSeq}`;
}

/** traceListResponseSchema is the list of the kept messages. */
export const traceListResponseSchema = z.strictObject({
  traces: z.array(
    z.strictObject({
      traceId: z.string(),
      sessionId: z.string(),
      profile: z.string(),
      startedAt: z.string(),
      status: z.string(),
      events: z.number(),
    }),
  ),
});

/** forgetTracesResponseSchema says how many traces were forgotten. */
export const forgetTracesResponseSchema = z.strictObject({ count: z.number() });

/** TraceNodeShape is the read-only node of the tree as it crosses the wire. */
export interface TraceNodeShape {
  path: string;
  kind: 'step' | 'model_call' | 'tool_call';
  name: string;
  index: number;
  status: 'pending' | 'running' | 'ended' | 'failed' | 'skipped' | 'stopped';
  attempt: number;
  startedMs?: number;
  durationMs?: number;
  retries: number;
  fallbacks: number;
  totalTokens?: number;
  costUsd?: number;
  reads: string[];
  wrote: string[];
  note?: string;
  highlighted: boolean;
  events: { seq: number; type: string }[];
  children: TraceNodeShape[];
}

/** traceNodeSchema is one node of the tree; `undefined` fields are left out of the JSON. */
export const traceNodeSchema: z.ZodType<TraceNodeShape> = z.lazy(() =>
  z.strictObject({
    path: z.string(),
    kind: z.enum(['step', 'model_call', 'tool_call']),
    name: z.string(),
    index: z.number(),
    status: z.enum(['pending', 'running', 'ended', 'failed', 'skipped', 'stopped']),
    attempt: z.number(),
    startedMs: z.number().optional(),
    durationMs: z.number().optional(),
    retries: z.number(),
    fallbacks: z.number(),
    totalTokens: z.number().optional(),
    costUsd: z.number().optional(),
    reads: z.array(z.string()),
    wrote: z.array(z.string()),
    note: z.string().optional(),
    highlighted: z.boolean(),
    events: z.array(z.strictObject({ seq: z.number(), type: z.string() })),
    children: z.array(traceNodeSchema),
  }),
);

/** traceTreeResponseSchema is the whole message as a tree, built on the server from its events, and the events a node names by sequence number. */
export const traceTreeResponseSchema = z.strictObject({
  events: z.array(
    z.strictObject({ traceId: z.string(), seq: z.number(), tMs: z.number(), type: z.string(), step: z.string(), attempt: z.number(), node: z.string(), data: z.record(z.string(), z.unknown()) }),
  ),
  tree: z.strictObject({
    traceId: z.string().optional(),
    profile: z.string().optional(),
    flow: z.string().optional(),
    snapshotVersion: z.number().optional(),
    profileHash: z.string().optional(),
    resumed: z.boolean(),
    request: z.unknown(),
    response: z.unknown(),
    steps: z.array(traceNodeSchema),
    status: z.enum(['running', 'completed', 'stopped', 'failed']),
    ended: z.boolean(),
    stop: z.strictObject({ kind: z.string(), reason: z.string(), step: z.string().optional() }).optional(),
    durationMs: z.number().optional(),
    totalTokens: z.number().optional(),
    costUsd: z.number().optional(),
    modelCalls: z.number().optional(),
    truncated: z.boolean(),
    lastSeq: z.number(),
  }),
});

/** traceStreamEventSchema is one event as the server-sent stream carries it (the service's own shape). */
export const traceStreamEventSchema = z.looseObject({
  trace_id: z.string(),
  seq: z.number(),
  t_ms: z.number(),
  type: z.string(),
  step: z.string(),
  attempt: z.number(),
  node: z.string(),
  data: z.record(z.string(), z.unknown()),
});
