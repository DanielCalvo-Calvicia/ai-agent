import { createAppError } from '../../domain/base/app-error';

// =============================================================================
// DASHBOARD ERRORS
// =============================================================================

/** ErrReadViewFailed: a view could not be read. */
export const ErrReadViewFailed = createAppError('ReadViewFailed');

/** ErrPreviewPromptFailed: the prompt preview could not be read. */
export const ErrPreviewPromptFailed = createAppError('PreviewPromptFailed');

/** ErrReadSwitchesFailed: the state of the switches could not be read. */
export const ErrReadSwitchesFailed = createAppError('ReadSwitchesFailed');
