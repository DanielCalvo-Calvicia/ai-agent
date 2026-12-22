import type { AppError } from '../../base/app-error';
import type { Brand } from '../../base/brand';
import { type Result, err, ok } from '../../base/result';
import * as domain from '../errors';
import { DEFINITION_PACK_MAX_LENGTH, DEFINITION_PACK_PATTERN } from '../rules';

// =============================================================================
// DefinitionPack
// =============================================================================

/** DefinitionPack is the name of the pack a definition lives in (`default`, `dynamics`, `robot`): lower-case letters, digits and `_`. */
export type DefinitionPack = Brand<string, 'DefinitionPack'>;

// -----------------------------------------------------------------------------
// ERRORS
// -----------------------------------------------------------------------------
const ErrDefinitionPackInvalid = domain.ErrDefinitionPackInvalid;

// -----------------------------------------------------------------------------
// CONSTRUCTORS
// -----------------------------------------------------------------------------

/** newDefinitionPack returns a DefinitionPack, or ErrDefinitionPackInvalid. */
export function newDefinitionPack(raw: string): Result<DefinitionPack, AppError> {
  const failure = validateDefinitionPack(raw);
  if (failure !== undefined) return err(failure);
  return ok(raw as DefinitionPack);
}

// -----------------------------------------------------------------------------
// VALIDATORS
// -----------------------------------------------------------------------------

/** validateDefinitionPack returns ErrDefinitionPackInvalid when the value is empty, too long or does not match the pattern. */
export function validateDefinitionPack(value: string): AppError | undefined {
  if (value.length === 0 || value.length > DEFINITION_PACK_MAX_LENGTH || !DEFINITION_PACK_PATTERN.test(value)) return ErrDefinitionPackInvalid;
  return undefined;
}

// -----------------------------------------------------------------------------
// OPERATIONS
// -----------------------------------------------------------------------------

/** newPackFor returns the pack to address a definition of this kind with: the DefinitionPack, or `''` for a kind that lives in no pack; ErrDefinitionPackInvalid for a bad pack. */
export function newPackFor(kind: string, raw: string): Result<string, AppError> {
  if (isPacklessKind(kind)) return ok('');
  return newDefinitionPack(raw);
}

/** isPacklessKind says whether a kind lives outside the packs (`price_list`: the prices of the providers, served under `/admin/prices`). */
export function isPacklessKind(kind: string): boolean {
  return kind === 'price_list';
}
