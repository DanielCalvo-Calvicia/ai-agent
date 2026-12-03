import { type AppError, createAppError, joinErrors as joinAppErrors } from '../base/app-error';

// =============================================================================
// TRACE ERRORS
// =============================================================================

// #############################################################################
// VALUE OBJECT ERRORS
// #############################################################################

// =============================================================================
// TraceId
// =============================================================================
/** ErrTraceIdInvalid: the id of a message is empty, too long, or has a character outside letters, digits, `.`, `_` and `-`. */
export const ErrTraceIdInvalid = createAppError('TraceIdInvalid');

// =============================================================================
// EventSeq
// =============================================================================
/** ErrEventSeqInvalid: the sequence number of an event is not a whole number of at least 1. */
export const ErrEventSeqInvalid = createAppError('EventSeqInvalid');

// =============================================================================
// NodePath
// =============================================================================
/** ErrNodePathInvalid: the place of an event in the tree is empty or has an empty or blank segment. */
export const ErrNodePathInvalid = createAppError('NodePathInvalid');

// #############################################################################
// ENTITY ERRORS
// #############################################################################

// =============================================================================
// TraceEvent
// =============================================================================
/** ErrTraceEventInvalid: an event has a type that is not on the closed list, a negative time, or an attempt that is not a whole number. */
export const ErrTraceEventInvalid = createAppError('TraceEventInvalid');

// #############################################################################
// ERROR COMPOSITION
// #############################################################################

/** joinErrors wraps cause in the contextual sentinel context without discarding either. */
export function joinErrors(context: AppError, cause: AppError): AppError {
  return joinAppErrors(context, cause);
}
