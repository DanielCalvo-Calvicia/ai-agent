import { newTraceId } from '@/application/public/trace';
import { errorResponse } from '../errors/api-errors';
import type { HandlerOptions, RouteHandler } from '../helpers/handler-options';
import { queryOf, segmentsAfter } from '../helpers/path-params';
import type { TraceStreamSource } from '../helpers/stream-source';
import { streamResponse } from '../response/stream-response';

// =============================================================================
// FOLLOW TRACE ROUTE
// =============================================================================

/** FOLLOW_TRACE_ROUTE declares where the live stream of a message is served (`/api/v1/traces/{id}/stream`). */
export const FOLLOW_TRACE_ROUTE = { method: 'GET', path: '/api/v1/traces/{id}/stream' } as const;

/**
 * createFollowTraceHandler passes the service's event stream through as a streamed response: the body is not read
 * here, so each event reaches the browser when the service writes it. `after` and `Last-Event-ID` say where to start;
 * the stream closes when the browser goes away.
 */
export function createFollowTraceHandler(source: TraceStreamSource, options: HandlerOptions): RouteHandler {
  return async (request) => {
    if (request.method !== 'GET') return errorResponse('MethodNotAllowed', { Allow: 'GET' });
    const [id, tail, ...rest] = segmentsAfter(request, 'traces');
    const traceId = id === undefined ? undefined : newTraceId(id);
    if (traceId === undefined || !traceId.ok || tail !== 'stream' || rest.length > 0) return errorResponse('InvalidRequest');
    const after = Number(queryOf(request, 'after') ?? '0');
    if (!Number.isInteger(after) || after < 0) return errorResponse('InvalidRequest');
    const lastEventId = request.headers.get('last-event-id') ?? undefined;
    try {
      const opened = await source.open({ traceId: traceId.value, afterSeq: after, lastEventId, signal: request.signal });
      if (opened.status === 200 && opened.body !== null) return streamResponse(opened.body);
      options.logger.warn('api.stream_refused', { route: 'follow-trace', status: opened.status });
      if (opened.status === 404) return errorResponse('NotFound');
      if (opened.status === 401 || opened.status === 403) return errorResponse('Unauthorized');
      return errorResponse('AgentUnreachable');
    } catch (error) {
      options.logger.error('api.crashed', { route: 'follow-trace', error: error instanceof Error ? error.name : 'unknown' });
      return errorResponse('InternalError');
    }
  };
}
