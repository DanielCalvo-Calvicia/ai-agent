import { type AppError, createAppError, joinErrors as joinAppErrors } from '../base/app-error';

// =============================================================================
// DASHBOARD ERRORS
// =============================================================================

// #############################################################################
// VALUE OBJECT ERRORS
// #############################################################################

// =============================================================================
// ViewName
// =============================================================================
/** ErrViewNameInvalid: the name of a view is not one of the views the service offers. */
export const ErrViewNameInvalid = createAppError('ViewNameInvalid');

// =============================================================================
// PromptSelection
// =============================================================================
/** ErrPromptSelectionInvalid: the profile or the step chosen for the prompt preview is not a valid name. */
export const ErrPromptSelectionInvalid = createAppError('PromptSelectionInvalid');

// #############################################################################
// ERROR COMPOSITION
// #############################################################################

/** joinErrors wraps cause in the contextual sentinel context without discarding either. */
export function joinErrors(context: AppError, cause: AppError): AppError {
  return joinAppErrors(context, cause);
}
