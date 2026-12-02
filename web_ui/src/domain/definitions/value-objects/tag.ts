import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { TAG_PATTERN } from '../rules';

// =============================================================================
// Tag
// =============================================================================

/** Tag is the label the user types for a new version of a definition: `v<major>-<minor>`, for example `v1-0`. */
export type Tag = Brand<string, 'Tag'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrTagInvalid = domain.ErrTagInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newTag returns a Tag, or ErrTagInvalid. The tag is typed by the user; it is never made up. */
export function newTag(raw: string): Result<Tag, AppError> {
  const failure = validateTag(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as Tag);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateTag returns ErrTagInvalid when the value is not `v<major>-<minor>`. */
export function validateTag(value: string): AppError | undefined {
  if (!TAG_PATTERN.test(value)) return ErrTagInvalid;
  return undefined;
}
