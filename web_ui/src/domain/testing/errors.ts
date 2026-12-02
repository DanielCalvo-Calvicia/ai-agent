import { type AppError, createAppError, joinErrors as joinAppErrors } from '../base/app-error';

// =============================================================================
// TESTING ERRORS
// =============================================================================

// #############################################################################
// VALUE OBJECT ERRORS
// #############################################################################

// =============================================================================
// SessionId
// =============================================================================
/** ErrSessionIdInvalid: the id of a session is empty, too long, or has a character outside letters, digits, `.`, `_`, `:` and `-`. */
export const ErrSessionIdInvalid = createAppError('SessionIdInvalid');

// =============================================================================
// ProfileName
// =============================================================================
/** ErrProfileNameInvalid: the profile name is empty, too long, or not lower-case letters, digits, `_` and `-` starting with a letter or a digit. */
export const ErrProfileNameInvalid = createAppError('ProfileNameInvalid');

// =============================================================================
// MessageText
// =============================================================================
/** ErrMessageTextInvalid: the text of a message is blank or longer than the page sends. */
export const ErrMessageTextInvalid = createAppError('MessageTextInvalid');

// =============================================================================
// PauseId
// =============================================================================
/** ErrPauseIdInvalid: the id of a question that waits is empty, too long, or has a character outside letters, digits, `.`, `_`, `:` and `-`. */
export const ErrPauseIdInvalid = createAppError('PauseIdInvalid');

// #############################################################################
// ERROR COMPOSITION
// #############################################################################

/** joinErrors wraps cause in the contextual sentinel context without discarding either. */
export function joinErrors(context: AppError, cause: AppError): AppError {
  return joinAppErrors(context, cause);
}
