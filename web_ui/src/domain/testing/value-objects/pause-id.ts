import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { ID_MAX_LENGTH, ID_PATTERN } from '../rules';

// =============================================================================
// PauseId
// =============================================================================

/** PauseId is the id of the question a run waits for, sent back with its answer: 1 to ID_MAX_LENGTH letters, digits, `.`, `_`, `:` or `-`. */
export type PauseId = Brand<string, 'PauseId'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrPauseIdInvalid = domain.ErrPauseIdInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newPauseId returns a PauseId, or ErrPauseIdInvalid. */
export function newPauseId(raw: string): Result<PauseId, AppError> {
  const failure = validatePauseId(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as PauseId);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validatePauseId returns ErrPauseIdInvalid when the value is empty, too long or has a character outside the pattern. */
export function validatePauseId(value: string): AppError | undefined {
  if (value.length === 0 || value.length > ID_MAX_LENGTH || !ID_PATTERN.test(value)) return ErrPauseIdInvalid;
  return undefined;
}
