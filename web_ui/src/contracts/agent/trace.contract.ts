import '../api/v1/zod-setup';
import { z } from 'zod';

// =============================================================================
// AGENT TRACE CONTRACT
// =============================================================================

/** agentTraceEventSchema is one event of a message. */
export const agentTraceEventSchema = z.looseObject({
  trace_id: z.string(),
  seq: z.number(),
  t_ms: z.number(),
  type: z.string(),
  step: z.string(),
  attempt: z.number(),
  node: z.string(),
  data: z.record(z.string(), z.unknown()),
});

/** agentTraceListSchema is `GET /internal/traces`. */
export const agentTraceListSchema = z.looseObject({
  data: z.looseObject({
    traces: z.array(
      z.looseObject({
        trace_id: z.string(),
        session_id: z.string(),
        profile: z.string().nullable(),
        started_at: z.string(),
        status: z.string(),
        events: z.number(),
      }),
    ),
  }),
});

/** agentTraceEventsSchema is `GET /internal/traces/{id}`. */
export const agentTraceEventsSchema = z.looseObject({
  data: z.looseObject({ trace_id: z.string(), ended: z.boolean(), last_seq: z.number(), events: z.array(agentTraceEventSchema) }),
});

/** agentForgetSchema is `DELETE /internal/traces[/{id}]`. */
export const agentForgetSchema = z.looseObject({ data: z.looseObject({ count: z.number() }) });
