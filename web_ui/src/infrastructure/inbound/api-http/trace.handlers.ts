import type { ForgetTracesPort, ListTracesPort, ReadTracePort } from '@/application/public/trace';
import type { HandlerOptions, RouteHandler } from './helpers/handler-options';
import type { TraceStreamSource } from './helpers/stream-source';
import { createFollowTraceHandler, FOLLOW_TRACE_ROUTE } from './routes/follow-trace';
import { createForgetTraceHandler, FORGET_TRACE_ROUTE } from './routes/forget-trace';
import { createForgetTracesHandler, FORGET_TRACES_ROUTE } from './routes/forget-traces';
import { createListTracesHandler, LIST_TRACES_ROUTE } from './routes/list-traces';
import { createReadTraceHandler, READ_TRACE_ROUTE } from './routes/read-trace';

// =============================================================================
// TRACE HANDLERS: which routes exist
// =============================================================================

/** TRACE_ROUTES is the complete list of the trace routes. */
export const TRACE_ROUTES = {
  listTraces: LIST_TRACES_ROUTE,
  readTrace: READ_TRACE_ROUTE,
  followTrace: FOLLOW_TRACE_ROUTE,
  forgetTraces: FORGET_TRACES_ROUTE,
  forgetTrace: FORGET_TRACE_ROUTE,
} as const;

/** TraceRouteName names one of them. */
export type TraceRouteName = keyof typeof TRACE_ROUTES;

/** TracePorts are what the handlers call: the inbound ports and the source of the live stream. */
export interface TracePorts {
  readonly listTraces: ListTracesPort;
  readonly readTrace: ReadTracePort;
  readonly forgetTraces: ForgetTracesPort;
  readonly stream: TraceStreamSource;
}

/** createTraceHandlers builds one Web-standard handler per route. */
export function createTraceHandlers(ports: TracePorts, options: HandlerOptions): Record<TraceRouteName, RouteHandler> {
  return {
    listTraces: createListTracesHandler(ports.listTraces, options),
    readTrace: createReadTraceHandler(ports.readTrace, options),
    followTrace: createFollowTraceHandler(ports.stream, options),
    forgetTraces: createForgetTracesHandler(ports.forgetTraces, options),
    forgetTrace: createForgetTraceHandler(ports.forgetTraces, options),
  };
}
