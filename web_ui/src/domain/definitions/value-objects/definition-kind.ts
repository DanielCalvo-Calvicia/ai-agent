import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { DEFINITION_KINDS, EDITABLE_KINDS, type DefinitionKindValue } from '../rules';

// =============================================================================
// DefinitionKind
// =============================================================================

/** DefinitionKind is one of the eight kinds of definition: profile, flow, step, model_set, mcp_server, prompt, state_fields or price_list. */
export type DefinitionKind = Brand<DefinitionKindValue, 'DefinitionKind'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrDefinitionKindInvalid = domain.ErrDefinitionKindInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newDefinitionKind returns a DefinitionKind, or ErrDefinitionKindInvalid. */
export function newDefinitionKind(raw: string): Result<DefinitionKind, AppError> {
  const failure = validateDefinitionKind(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as DefinitionKind);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateDefinitionKind returns ErrDefinitionKindInvalid when the value is not one of the eight kinds. */
export function validateDefinitionKind(value: string): AppError | undefined {
  if (!(DEFINITION_KINDS as readonly string[]).includes(value)) return ErrDefinitionKindInvalid;
  return undefined;
}

// -----------------------------------------------------------------------------
// OPERATIONS
// -----------------------------------------------------------------------------

/** isEditableKind says whether a tagged copy of this kind can be made from the page (`state_fields` and `price_list` cannot). */
export function isEditableKind(kind: DefinitionKind): boolean {
  return (EDITABLE_KINDS as readonly string[]).includes(kind);
}
