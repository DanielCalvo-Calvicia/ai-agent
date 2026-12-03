import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';

// =============================================================================
// EventSeq
// =============================================================================

/** EventSeq is the sequence number of an event inside its message: 1, 2, 3... in the order the service wrote them. */
export type EventSeq = Brand<number, 'EventSeq'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrEventSeqInvalid = domain.ErrEventSeqInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newEventSeq returns an EventSeq, or ErrEventSeqInvalid. */
export function newEventSeq(raw: number): Result<EventSeq, AppError> {
  const failure = validateEventSeq(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as EventSeq);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateEventSeq returns ErrEventSeqInvalid when the value is not a whole number of at least 1. */
export function validateEventSeq(value: number): AppError | undefined {
  if (!Number.isInteger(value) || value < 1) return ErrEventSeqInvalid;
  return undefined;
}
