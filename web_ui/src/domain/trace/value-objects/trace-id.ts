import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { TRACE_ID_MAX_LENGTH, TRACE_ID_PATTERN } from '../rules';

// =============================================================================
// TraceId
// =============================================================================

/** TraceId is the id of a message, the `request_id` the page sends: 1 to TRACE_ID_MAX_LENGTH letters, digits, `.`, `_` or `-`. */
export type TraceId = Brand<string, 'TraceId'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrTraceIdInvalid = domain.ErrTraceIdInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newTraceId returns a TraceId, or ErrTraceIdInvalid. */
export function newTraceId(raw: string): Result<TraceId, AppError> {
  const failure = validateTraceId(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as TraceId);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateTraceId returns ErrTraceIdInvalid when the value is empty, too long or has a character outside the pattern. */
export function validateTraceId(value: string): AppError | undefined {
  if (value.length === 0 || value.length > TRACE_ID_MAX_LENGTH || !TRACE_ID_PATTERN.test(value)) return ErrTraceIdInvalid;
  return undefined;
}
