import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { DEFINITION_NAME_MAX_LENGTH, DEFINITION_NAME_PATTERN, PROFILE_LOCAL_NAME_PATTERN, PROMPT_NAME_PATTERN } from '../rules';

// =============================================================================
// DefinitionName
// =============================================================================

/** DefinitionName is the name of a definition, which is also the name of its file; for a prompt it is a path such as `prompts/1_triage.txt`. */
export type DefinitionName = Brand<string, 'DefinitionName'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrDefinitionNameInvalid = domain.ErrDefinitionNameInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newDefinitionName returns a DefinitionName for the kind, or ErrDefinitionNameInvalid. */
export function newDefinitionName(kind: string, raw: string): Result<DefinitionName, AppError> {
  const failure = validateDefinitionName(kind, raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as DefinitionName);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateDefinitionName returns ErrDefinitionNameInvalid when the value is empty, too long, has a character outside the pattern of its kind, or (a prompt) has `..`; a profile name is lower-case letters, digits and `_` only. */
export function validateDefinitionName(kind: string, value: string): AppError | undefined {
  if (value.length === 0 || value.length > DEFINITION_NAME_MAX_LENGTH) return ErrDefinitionNameInvalid;
  if (kind === 'prompt') {
    if (!PROMPT_NAME_PATTERN.test(value) || value.includes('..')) return ErrDefinitionNameInvalid;
    return undefined;
  }
  if (kind === 'profile') return PROFILE_LOCAL_NAME_PATTERN.test(value) ? undefined : ErrDefinitionNameInvalid;
  if (!DEFINITION_NAME_PATTERN.test(value)) return ErrDefinitionNameInvalid;
  return undefined;
}
