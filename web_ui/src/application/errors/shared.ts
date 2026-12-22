import { createAppError } from '../../domain/base/app-error';

// =============================================================================
// SHARED ERRORS
// =============================================================================

// What any call to the service can come back with. The adapters turn a transport failure or a status into one of these.

/** ErrAgentUnreachable: the service did not answer (not started, wrong address, timed out). */
export const ErrAgentUnreachable = createAppError('AgentUnreachable');

/** ErrSwitchOff: the route does not exist (404): the switch of its group is off in the service. The page says which one and never breaks. */
export const ErrSwitchOff = createAppError('SwitchOff');

/** ErrUnauthorized: the service refused the admin token (401), or this project has none. */
export const ErrUnauthorized = createAppError('Unauthorized');

/** ErrAgentRejected: the service refused the request (a 4xx other than 401, 404 and 409). */
export const ErrAgentRejected = createAppError('AgentRejected');

/** ErrAgentAnswerInvalid: the answer is not in the shape the contract says. */
export const ErrAgentAnswerInvalid = createAppError('AgentAnswerInvalid');

/** ErrDefinitionExists: a create-only request found the name taken (409): nothing was written. */
export const ErrDefinitionExists = createAppError('DefinitionExists');

/** ErrPackNotFound: the pack of the request does not exist in the service (`PACK_NOT_FOUND`, ADR-025). */
export const ErrPackNotFound = createAppError('PackNotFound');

/** ErrPackReadOnly: the pack is installed as a package and cannot be written (`PACK_READ_ONLY`): reading is allowed, writing is not. */
export const ErrPackReadOnly = createAppError('PackReadOnly');

/** ErrDefinitionNotFound: there is no such definition (or, for a trace, no such message). */
export const ErrNotFound = createAppError('NotFound');
