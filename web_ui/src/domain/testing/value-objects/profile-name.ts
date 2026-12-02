import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { PROFILE_NAME_MAX_LENGTH, PROFILE_NAME_PATTERN } from '../rules';

// =============================================================================
// ProfileName
// =============================================================================

/** ProfileName is the name of a profile the service runs: lower-case letters, digits, `_` and `-`, starting with a letter or a digit. */
export type ProfileName = Brand<string, 'ProfileName'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrProfileNameInvalid = domain.ErrProfileNameInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newProfileName returns a ProfileName, or ErrProfileNameInvalid. */
export function newProfileName(raw: string): Result<ProfileName, AppError> {
  const failure = validateProfileName(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as ProfileName);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateProfileName returns ErrProfileNameInvalid when the value is empty, too long or does not match the pattern. */
export function validateProfileName(value: string): AppError | undefined {
  if (value.length === 0 || value.length > PROFILE_NAME_MAX_LENGTH || !PROFILE_NAME_PATTERN.test(value)) return ErrProfileNameInvalid;
  return undefined;
}
