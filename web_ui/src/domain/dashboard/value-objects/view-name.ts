import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { VIEW_NAMES, type ViewNameValue } from '../rules';

// =============================================================================
// ViewName
// =============================================================================

/** ViewName is one of the views of the service: sessions, profiles, flows, steps, models, prompts, schemas, mcp, configuration or usage. */
export type ViewName = Brand<ViewNameValue, 'ViewName'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrViewNameInvalid = domain.ErrViewNameInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newViewName returns a ViewName, or ErrViewNameInvalid. */
export function newViewName(raw: string): Result<ViewName, AppError> {
  const failure = validateViewName(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as ViewName);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateViewName returns ErrViewNameInvalid when the value is not in the closed list of views. */
export function validateViewName(value: string): AppError | undefined {
  if (!(VIEW_NAMES as readonly string[]).includes(value)) return ErrViewNameInvalid;
  return undefined;
}
