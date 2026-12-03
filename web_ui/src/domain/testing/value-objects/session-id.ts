import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { ID_MAX_LENGTH, ID_PATTERN } from '../rules';

// =============================================================================
// SessionId
// =============================================================================

/** SessionId is the id the service gave a session: 1 to ID_MAX_LENGTH letters, digits, `.`, `_`, `:` or `-`. */
export type SessionId = Brand<string, 'SessionId'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrSessionIdInvalid = domain.ErrSessionIdInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newSessionId returns a SessionId, or ErrSessionIdInvalid. */
export function newSessionId(raw: string): Result<SessionId, AppError> {
  const failure = validateSessionId(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as SessionId);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateSessionId returns ErrSessionIdInvalid when the value is empty, too long or has a character outside the pattern. */
export function validateSessionId(value: string): AppError | undefined {
  if (value.length === 0 || value.length > ID_MAX_LENGTH || !ID_PATTERN.test(value)) return ErrSessionIdInvalid;
  return undefined;
}
