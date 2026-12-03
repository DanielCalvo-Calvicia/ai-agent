import { traceStreamEventSchema, traceStreamPath } from '@/contracts/api/v1/traces/traces.contract';
import type { TraceStreamListenerOutboundDTO, TraceStreamPort } from '@/application/public/trace';

// =============================================================================
// TRACE STREAM (EVENT SOURCE)
// =============================================================================

/** EventSourceLike is the part of the browser's EventSource this adapter uses; tests give it a fake. */
export interface EventSourceLike {
  onmessage: ((event: { data: string }) => void) | null;
  onerror: (() => void) | null;
  readonly readyState: number;
  addEventListener(type: string, listener: (event: { data: string }) => void): void;
  close(): void;
}

/** CLOSED is the `readyState` of an EventSource that will not reconnect. */
const CLOSED = 2;

/**
 * EventSourceTraceStream implements TraceStreamPort with the browser's EventSource on the page's own origin
 * (so no Authorization header is needed in the browser: the server adds the token). An event the contract does not
 * know is skipped. A dropped connection is retried by the browser itself with `Last-Event-ID`; only a stream that
 * will not reconnect is reported as a failure, with the code `StreamClosed`.
 */
export class EventSourceTraceStream implements TraceStreamPort {
  constructor(
    private readonly baseUrl: string,
    private readonly create: (url: string) => EventSourceLike,
  ) {}

  open(traceId: string, afterSeq: number, listener: TraceStreamListenerOutboundDTO): () => void {
    const source = this.create(`${this.baseUrl}${traceStreamPath(traceId, afterSeq)}`);
    let finished = false;
    const finish = (): void => {
      finished = true;
      source.close();
    };
    source.onmessage = (message) => {
      let json: unknown;
      try {
        json = JSON.parse(message.data);
      } catch {
        return;
      }
      const event = traceStreamEventSchema.safeParse(json);
      if (!event.success) return;
      const { trace_id: id, seq, t_ms: tMs, type, step, attempt, node, data } = event.data;
      listener.onEvent({ traceId: id, seq, tMs, type, step, attempt, node, data });
    };
    source.addEventListener('end', () => {
      if (finished) return;
      finish();
      listener.onEnd();
    });
    source.addEventListener('lost', () => {
      if (finished) return;
      finish();
      listener.onLost();
    });
    source.onerror = () => {
      if (finished || source.readyState !== CLOSED) return;
      finish();
      listener.onFailure('StreamClosed');
    };
    return finish;
  }
}
