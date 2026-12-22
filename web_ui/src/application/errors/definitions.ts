import { createAppError } from '../../domain/base/app-error';

// =============================================================================
// DEFINITIONS ERRORS
// =============================================================================

/** ErrReadDefinitionFailed: a definition could not be read. */
export const ErrReadDefinitionFailed = createAppError('ReadDefinitionFailed');

/** ErrListDependentsFailed: the definitions that use another one could not be listed. */
export const ErrListDependentsFailed = createAppError('ListDependentsFailed');

/** ErrKindReadOnly: this kind of definition cannot be copied or removed from the page (`state_fields` and `price_list`). */
export const ErrKindReadOnly = createAppError('KindReadOnly');

/** ErrCreateFailed: the new version could not be created and nothing it started remains. */
export const ErrCreateFailed = createAppError('CreateFailed');

/** ErrChainRolledBack: a definition of the chain was refused, so the ones already created were removed. The cause says which one and what was rolled back. */
export const ErrChainRolledBack = createAppError('ChainRolledBack');

/** ErrNotTagged: only a version made on the page (a name ending in `_v<major>-<minor>`; for a profile `_v<major>_<minor>`) can be removed from it. */
export const ErrNotTagged = createAppError('NotTagged');

/** ErrRemoveFailed: the tagged version could not be removed (the service refuses a removal something still uses). */
export const ErrRemoveFailed = createAppError('RemoveFailed');
