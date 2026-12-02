import type { AppError } from '@/domain/base/app-error';
import type { Result } from '@/domain/base/result';
import { forgetTracesResponseSchema, TRACES_PATH, traceEventsPath, traceListResponseSchema, traceTreeResponseSchema } from '@/contracts/api/v1/traces/traces.contract';
import type {
  ForgetTracesInboundDTO,
  ForgetTracesOutboundDTO,
  ForgetTracesPort,
  ListTracesPort,
  ReadTraceInboundDTO,
  ReadTraceOutboundDTO,
  ReadTracePort,
  TraceListInboundDTO,
  TraceListOutboundDTO,
  TraceTree,
} from '@/application/public/trace';
import { callApi } from '../../_shared/http-client/call-api';
import type { HttpTransport } from '../../_shared/http-client/http-transport';

// =============================================================================
// TRACE API CLIENTS
// =============================================================================

/** ListTracesHttpClient implements ListTracesPort over this project's server. */
export class ListTracesHttpClient implements ListTracesPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: TraceListInboundDTO): Promise<Result<TraceListOutboundDTO, AppError>> {
    const query = input.sessionId === undefined ? '' : `?sessionId=${encodeURIComponent(input.sessionId)}`;
    return callApi(this.transport, { method: 'GET', path: `${TRACES_PATH}${query}`, success: traceListResponseSchema });
  }
}

/** ReadTraceHttpClient implements ReadTracePort: the server builds the tree from the events and the browser gets the tree. */
export class ReadTraceHttpClient implements ReadTracePort {
  constructor(private readonly transport: HttpTransport) {}

  async execute(input: ReadTraceInboundDTO): Promise<Result<ReadTraceOutboundDTO, AppError>> {
    const answer = await callApi(this.transport, { method: 'GET', path: traceEventsPath(input.traceId), success: traceTreeResponseSchema });
    return answer.ok ? { ok: true, value: { tree: answer.value.tree as unknown as TraceTree, events: answer.value.events as unknown as ReadTraceOutboundDTO['events'] } } : answer;
  }
}

/** ForgetTracesHttpClient implements ForgetTracesPort over this project's server. */
export class ForgetTracesHttpClient implements ForgetTracesPort {
  constructor(private readonly transport: HttpTransport) {}

  execute(input: ForgetTracesInboundDTO): Promise<Result<ForgetTracesOutboundDTO, AppError>> {
    const path = input.traceId === undefined ? TRACES_PATH : traceEventsPath(input.traceId);
    return callApi(this.transport, { method: 'DELETE', path, success: forgetTracesResponseSchema });
  }
}
