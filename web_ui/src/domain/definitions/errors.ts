import { type AppError, createAppError, joinErrors as joinAppErrors } from '../base/app-error';

// =============================================================================
// DEFINITIONS ERRORS
// =============================================================================

// #############################################################################
// VALUE OBJECT ERRORS
// #############################################################################

// =============================================================================
// Tag
// =============================================================================
/** ErrTagInvalid: the tag is not `v<major>-<minor>` (for example `v1-0`). */
export const ErrTagInvalid = createAppError('TagInvalid');

// =============================================================================
// DefinitionKind
// =============================================================================
/** ErrDefinitionKindInvalid: the kind is not one of the eight kinds of definition the service knows. */
export const ErrDefinitionKindInvalid = createAppError('DefinitionKindInvalid');

// =============================================================================
// DefinitionPack
// =============================================================================
/** ErrDefinitionPackInvalid: the pack is empty, too long, or not lower-case letters, digits and `_` (a definition lives in one pack, ADR-025). */
export const ErrDefinitionPackInvalid = createAppError('DefinitionPackInvalid');

// =============================================================================
// DefinitionName
// =============================================================================
/** ErrDefinitionNameInvalid: the name is empty, too long, or has a character outside letters, digits, `_`, `-` and, for a prompt, `/` and `.`. */
export const ErrDefinitionNameInvalid = createAppError('DefinitionNameInvalid');

// #############################################################################
// ERROR COMPOSITION
// #############################################################################

/** joinErrors wraps cause in the contextual sentinel context without discarding either. */
export function joinErrors(context: AppError, cause: AppError): AppError {
  return joinAppErrors(context, cause);
}
