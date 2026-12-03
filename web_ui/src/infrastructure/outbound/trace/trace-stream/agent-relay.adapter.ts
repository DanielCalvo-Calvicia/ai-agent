import type { AgentTransport } from '../../_shared/agent-http/agent-transport';

// =============================================================================
// AGENT TRACE RELAY
// =============================================================================

/** RelayRequest is what the web server asks of the stream of one message. */
interface RelayRequest {
  readonly traceId: string;
  readonly afterSeq: number;
  readonly lastEventId: string | undefined;
  readonly signal: AbortSignal;
}

/**
 * AgentTraceRelay opens the live stream of a message on the service and hands its body back unread: the events
 * pass through the web server one by one, never held back. `Last-Event-ID` is passed on so a reconnecting browser
 * gets the events after the last one it saw. Without an admin token it does not call and says 401.
 */
export class AgentTraceRelay {
  constructor(
    private readonly transport: AgentTransport,
    private readonly bearer: () => string | undefined,
  ) {}

  async open(request: RelayRequest): Promise<{ readonly status: number; readonly body: ReadableStream<Uint8Array> | null }> {
    const token = this.bearer();
    if (token === undefined) return { status: 401, body: null };
    const headers: Record<string, string> = request.lastEventId === undefined ? {} : { 'Last-Event-ID': request.lastEventId };
    try {
      return await this.transport.openStream({
        method: 'GET',
        path: `/internal/traces/${encodeURIComponent(request.traceId)}/stream?after=${request.afterSeq}`,
        bearer: token,
        headers,
        signal: request.signal,
      });
    } catch {
      return { status: 502, body: null };
    }
  }
}
