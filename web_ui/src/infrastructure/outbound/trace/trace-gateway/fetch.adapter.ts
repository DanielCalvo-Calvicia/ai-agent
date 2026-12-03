import type { AppError } from '@/domain/base/app-error';
import { type Result, err, ok } from '@/domain/base/result';
import { agentForgetSchema, agentTraceEventsSchema, agentTraceListSchema } from '@/contracts/agent/trace.contract';
import { ErrUnauthorized } from '@/application/public/shared';
import type { ForgetTracesOutboundDTO, TraceEventsOutboundDTO, TraceGatewayPort, TraceListOutboundDTO } from '@/application/public/trace';
import { callAgent } from '../../_shared/agent-http/call-agent';
import type { AgentTransport } from '../../_shared/agent-http/agent-transport';
import { toEventDto } from '../helpers/trace-mappers';

// =============================================================================
// TRACE GATEWAY (FETCH)
// =============================================================================

/** BearerSource gives the admin token when this project has one; it is read for every call and never kept in a field that is logged. */
export type BearerSource = () => string | undefined;

/** FetchTraceGateway calls the trace routes of the service with the admin token. Without a token it does not call. */
export class FetchTraceGateway implements TraceGatewayPort {
  constructor(
    private readonly transport: AgentTransport,
    private readonly bearer: BearerSource,
  ) {}

  async listTraces(sessionId: string | undefined): Promise<Result<TraceListOutboundDTO, AppError>> {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    const query = sessionId === undefined ? '' : `?session_id=${encodeURIComponent(sessionId)}`;
    const answer = await callAgent(this.transport, { method: 'GET', path: `/internal/traces${query}`, bearer: token }, agentTraceListSchema);
    if (!answer.ok) return answer;
    return ok({
      traces: answer.value.data.traces.map((trace) => ({
        traceId: trace.trace_id,
        sessionId: trace.session_id,
        profile: trace.profile ?? '',
        startedAt: trace.started_at,
        status: trace.status,
        events: trace.events,
      })),
    });
  }

  async readTrace(traceId: string, afterSeq: number): Promise<Result<TraceEventsOutboundDTO, AppError>> {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    const path = `/internal/traces/${encodeURIComponent(traceId)}?after=${afterSeq}`;
    const answer = await callAgent(this.transport, { method: 'GET', path, bearer: token }, agentTraceEventsSchema);
    if (!answer.ok) return answer;
    const { events, ended, last_seq: lastSeq } = answer.value.data;
    return ok({ events: events.map(toEventDto), ended, lastSeq });
  }

  async forgetTraces(traceId: string | undefined): Promise<Result<ForgetTracesOutboundDTO, AppError>> {
    const token = this.bearer();
    if (token === undefined) return err(ErrUnauthorized);
    const path = traceId === undefined ? '/internal/traces' : `/internal/traces/${encodeURIComponent(traceId)}`;
    const answer = await callAgent(this.transport, { method: 'DELETE', path, bearer: token }, agentForgetSchema);
    if (!answer.ok) return answer;
    return ok({ count: answer.value.data.count });
  }
}
