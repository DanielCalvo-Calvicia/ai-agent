import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { MESSAGE_MAX_LENGTH } from '../rules';

// =============================================================================
// MessageText
// =============================================================================

/** MessageText is what the user says in one message: not blank, at most MESSAGE_MAX_LENGTH characters. It is sent exactly as typed. */
export type MessageText = Brand<string, 'MessageText'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrMessageTextInvalid = domain.ErrMessageTextInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newMessageText returns a MessageText, or ErrMessageTextInvalid. The text is not trimmed or changed. */
export function newMessageText(raw: string): Result<MessageText, AppError> {
  const failure = validateMessageText(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as MessageText);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateMessageText returns ErrMessageTextInvalid when the value is blank or too long. */
export function validateMessageText(value: string): AppError | undefined {
  if (value.trim().length === 0 || value.length > MESSAGE_MAX_LENGTH) return ErrMessageTextInvalid;
  return undefined;
}
