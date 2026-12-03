import { createAppError } from '../../domain/base/app-error';

// =============================================================================
// TRACE ERRORS
// =============================================================================

/** ErrListTracesFailed: the kept messages could not be listed. */
export const ErrListTracesFailed = createAppError('ListTracesFailed');

/** ErrReadTraceFailed: the events of a message could not be read. */
export const ErrReadTraceFailed = createAppError('ReadTraceFailed');

/** ErrForgetTracesFailed: the traces could not be forgotten. */
export const ErrForgetTracesFailed = createAppError('ForgetTracesFailed');

/** ErrFollowTraceFailed: the live stream of a message failed. */
export const ErrFollowTraceFailed = createAppError('FollowTraceFailed');
