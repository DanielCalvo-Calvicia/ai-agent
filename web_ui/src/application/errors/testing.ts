import { createAppError } from '../../domain/base/app-error';

// =============================================================================
// TESTING ERRORS
// =============================================================================

/** ErrStartSessionFailed: a session could not be started. */
export const ErrStartSessionFailed = createAppError('StartSessionFailed');

/** ErrSendMessageFailed: a message could not be sent. */
export const ErrSendMessageFailed = createAppError('SendMessageFailed');

/** ErrEndSessionFailed: a session could not be ended. */
export const ErrEndSessionFailed = createAppError('EndSessionFailed');

/** ErrUserIdInvalid: the user id is shorter than 3 or longer than 128 characters. */
export const ErrUserIdInvalid = createAppError('UserIdInvalid');

/** ErrUsernameRequired: the service needs a user name to start a session. */
export const ErrUsernameRequired = createAppError('UsernameRequired');

/** ErrInputsInvalid: the inputs typed for a message are not a JSON object. */
export const ErrInputsInvalid = createAppError('InputsInvalid');

/** ErrProfileRequired: a message needs a profile (`<pack>-<profile>`, for example `default-chat`): the service refuses one with none (`PROFILE_REQUIRED`) and the page does not send it. */
export const ErrProfileRequired = createAppError('ProfileRequired');

/** ErrNoSession: there is no started session to send to or to end. */
export const ErrNoSession = createAppError('NoSession');
