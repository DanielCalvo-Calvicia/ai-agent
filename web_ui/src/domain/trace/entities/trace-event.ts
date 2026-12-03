import type { AppError } from '../../base/app-error';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { EVENT_TYPES, type TraceEventType } from '../rules';
import { type EventSeq, newEventSeq } from '../value-objects/event-seq';
import { type NodePath, newNodePath } from '../value-objects/node-path';
import { type TraceId, newTraceId } from '../value-objects/trace-id';

// =============================================================================
// TraceEvent
// =============================================================================

/** TraceEvent is one thing the service wrote while it ran a message: what happened, when, and where in the tree. */
export interface TraceEvent {
  readonly traceId: TraceId;
  readonly seq: EventSeq;
  /** tMs is the number of milliseconds since the message was accepted. */
  readonly tMs: number;
  readonly type: TraceEventType;
  /** step is the step the event belongs to; empty for an event of the message itself. */
  readonly step: string;
  readonly attempt: number;
  readonly node: NodePath;
  /** data is what the event carries; its keys depend on the type and are read by the operations that need them. */
  readonly data: Readonly<Record<string, unknown>>;
}

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrTraceEventInvalid = domain.ErrTraceEventInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newTraceEvent returns a TraceEvent, or the error of the first part that is not valid (ErrTraceEventInvalid for the type, the time or the attempt). */
export function newTraceEvent(raw: {
  readonly traceId: string;
  readonly seq: number;
  readonly tMs: number;
  readonly type: string;
  readonly step: string;
  readonly attempt: number;
  readonly node: string;
  readonly data: Readonly<Record<string, unknown>>;
}): Result<TraceEvent, AppError> {
  const traceId = newTraceId(raw.traceId);
  if (!traceId.ok) return err(traceId.error);
  const seq = newEventSeq(raw.seq);
  if (!seq.ok) return err(seq.error);
  const node = newNodePath(raw.node);
  if (!node.ok) return err(node.error);
  const failure = validateTraceEvent(raw);
  if (failure !== undefined) return err(failure);
  return ok({
    traceId: traceId.value,
    seq: seq.value,
    tMs: raw.tMs,
    type: raw.type as TraceEventType,
    step: raw.step,
    attempt: raw.attempt,
    node: node.value,
    data: raw.data,
  });
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateTraceEvent returns ErrTraceEventInvalid when the type is not on the list, the time is negative or the attempt is not a whole number of at least 0. */
export function validateTraceEvent(raw: { readonly type: string; readonly tMs: number; readonly attempt: number }): AppError | undefined {
  if (!(EVENT_TYPES as readonly string[]).includes(raw.type)) return ErrTraceEventInvalid;
  if (!Number.isFinite(raw.tMs) || raw.tMs < 0) return ErrTraceEventInvalid;
  if (!Number.isInteger(raw.attempt) || raw.attempt < 0) return ErrTraceEventInvalid;
  return undefined;
}
