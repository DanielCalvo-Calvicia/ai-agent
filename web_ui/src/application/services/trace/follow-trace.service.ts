import { ObservableStore } from '../../../domain/base/observable-store';
import type { TraceEvent } from '../../../domain/trace/entities/trace-event';
import { buildTraceTree } from '../../../domain/trace/operations/build-trace-tree';
import { newTraceId } from '../../../domain/trace/value-objects/trace-id';
import type { FollowTraceStateOutboundDTO } from '../../dtos/trace/follow-trace-state.outbound';
import { ErrFollowTraceFailed } from '../../errors/trace';
import { toTraceEvent } from '../../mappers/trace/trace-event.mapper';
import type { FollowTracePort } from '../../ports/inbound/trace/follow-trace.port';
import type { TraceStreamPort } from '../../ports/outbound/trace/trace-stream.port';
import type { LoggerPort } from '../../ports/outbound/shared/logger.port';

// =============================================================================
// FOLLOW TRACE SERVICE
// =============================================================================

const IDLE: FollowTraceStateOutboundDTO = { traceId: undefined, status: 'idle', tree: undefined, events: [], errorCode: undefined };

/**
 * FollowTraceService follows one message live. Every event rebuilds the tree with buildTraceTree, so the tree of a
 * running message is the tree of a finished one with fewer events. A repeated event (a reconnect that replays) is ignored.
 */
export class FollowTraceService extends ObservableStore<FollowTraceStateOutboundDTO> implements FollowTracePort {
  private events: TraceEvent[] = [];
  private lastSeq = 0;
  private close: (() => void) | undefined;
  private traceId = '';

  constructor(
    private readonly stream: TraceStreamPort,
    private readonly logger: LoggerPort,
  ) {
    super(IDLE);
  }

  follow(traceId: string): void {
    this.closeStream();
    const checked = newTraceId(traceId);
    if (!checked.ok) {
      this.setState({ ...IDLE, status: 'failed', errorCode: checked.error.code });
      return;
    }
    this.traceId = checked.value;
    this.events = [];
    this.lastSeq = 0;
    this.open();
  }

  retry(): void {
    if (this.traceId.length === 0) return;
    this.closeStream();
    this.open();
  }

  stop(): void {
    this.closeStream();
    this.traceId = '';
    this.events = [];
    this.lastSeq = 0;
    this.setState(IDLE);
  }

  private open(): void {
    const opened = this.traceId;
    this.setState({ traceId: opened, status: 'waiting', tree: this.events.length === 0 ? undefined : buildTraceTree(this.events), events: this.events, errorCode: undefined });
    this.close = this.stream.open(opened, this.lastSeq, {
      onEvent: (raw) => {
        if (opened !== this.traceId) return;
        const event = toTraceEvent(raw);
        if (!event.ok) {
          this.logger.warn('trace.event_refused', { code: event.error.code });
          return;
        }
        if (event.value.seq <= this.lastSeq) return;
        this.lastSeq = event.value.seq;
        this.events = [...this.events, event.value];
        this.setState({ traceId: opened, status: 'following', tree: buildTraceTree(this.events), events: this.events, errorCode: undefined });
      },
      onEnd: () => {
        if (opened !== this.traceId) return;
        this.setState({ ...this.getState(), status: 'ended' });
      },
      onLost: () => {
        if (opened !== this.traceId) return;
        this.setState({ ...this.getState(), status: 'lost' });
      },
      onFailure: (code) => {
        if (opened !== this.traceId) return;
        this.logger.warn('trace.stream_failed', { code });
        this.setState({ ...this.getState(), status: 'failed', errorCode: code === '' ? ErrFollowTraceFailed.code : code });
      },
    });
  }

  private closeStream(): void {
    if (this.close !== undefined) this.close();
    this.close = undefined;
  }
}
