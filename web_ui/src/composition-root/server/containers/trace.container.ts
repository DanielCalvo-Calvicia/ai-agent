import { createTraceHandlers, type TraceRouteName } from '@/infrastructure/inbound/api-http/trace.handlers';
import type { RouteHandler } from '@/infrastructure/inbound/api-http/helpers/handler-options';
import { FetchTraceGateway } from '@/infrastructure/outbound/trace/trace-gateway/fetch.adapter';
import { AgentTraceRelay } from '@/infrastructure/outbound/trace/trace-stream/agent-relay.adapter';
import { ForgetTracesService, ListTracesService, ReadTraceService } from '@/application/public/trace';
import { createServerRuntime, respondWithSharedRuntime, type ServerOverrides, type ServerRuntime } from './server-runtime';

// =============================================================================
// TRACE SERVER CONTAINER
// =============================================================================

/** buildTraceContainer wires the trace use cases over the trace routes of the service, and the live stream relay. */
export function buildTraceContainer(runtime: ServerRuntime): Record<TraceRouteName, RouteHandler> {
  const gateway = new FetchTraceGateway(runtime.transport, runtime.bearer);
  return createTraceHandlers(
    {
      listTraces: new ListTracesService(gateway),
      readTrace: new ReadTraceService(gateway),
      forgetTraces: new ForgetTracesService(gateway),
      stream: new AgentTraceRelay(runtime.transport, runtime.bearer),
    },
    { logger: runtime.logger },
  );
}

/** createTraceServerContainer builds a runtime and the handlers (tests and tools). */
export function createTraceServerContainer(overrides: ServerOverrides = {}): Record<TraceRouteName, RouteHandler> {
  return buildTraceContainer(createServerRuntime(overrides));
}

/** handleTraceRequest is what the Next route files of the trace API call. */
export function handleTraceRequest(route: TraceRouteName, request: Request): Promise<Response> {
  return respondWithSharedRuntime((runtime) => buildTraceContainer(runtime)[route](request));
}
