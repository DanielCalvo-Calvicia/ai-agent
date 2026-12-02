import type { AppError } from '../../base/app-error';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { SELECTION_NAME_MAX_LENGTH, SELECTION_NAME_PATTERN } from '../rules';

// =============================================================================
// PromptSelection
// =============================================================================

/** PromptSelection is the profile and the step whose final system prompt the page asks to see. */
export interface PromptSelection {
  readonly profile: string;
  readonly step: string;
}

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrPromptSelectionInvalid = domain.ErrPromptSelectionInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newPromptSelection returns a PromptSelection, or ErrPromptSelectionInvalid. */
export function newPromptSelection(profile: string, step: string): Result<PromptSelection, AppError> {
  const failure = validatePromptSelection(profile, step);
  if (failure !== undefined) return err(failure);
  return ok({ profile, step });
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validatePromptSelection returns ErrPromptSelectionInvalid when the profile or the step is empty, too long or has a character outside the pattern. */
export function validatePromptSelection(profile: string, step: string): AppError | undefined {
  for (const name of [profile, step]) {
    if (name.length === 0 || name.length > SELECTION_NAME_MAX_LENGTH || !SELECTION_NAME_PATTERN.test(name)) return ErrPromptSelectionInvalid;
  }
  return undefined;
}
