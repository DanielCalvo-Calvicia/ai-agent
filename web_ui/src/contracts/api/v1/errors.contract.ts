import './zod-setup';
import { z } from 'zod';

// =============================================================================
// API ERROR CONTRACT
// =============================================================================

/**
 * API_ERROR_CODES lists every error code the browser may receive from this project's server. The text shown to
 * the user is chosen by the browser from the code; the server never sends a message of the service.
 */
export const API_ERROR_CODES = [
  'InvalidRequest',
  'MethodNotAllowed',
  'OriginNotAllowed',
  'ServerMisconfigured',
  'InternalError',
  'AgentUnreachable',
  'SwitchOff',
  'Unauthorized',
  'AgentRejected',
  'AgentAnswerInvalid',
  'DefinitionExists',
  'PackNotFound',
  'PackReadOnly',
  'NotFound',
  'StartSessionFailed',
  'SendMessageFailed',
  'EndSessionFailed',
  'UserIdInvalid',
  'UsernameRequired',
  'InputsInvalid',
  'ProfileRequired',
  'NoSession',
  'ListTracesFailed',
  'ReadTraceFailed',
  'ForgetTracesFailed',
  'FollowTraceFailed',
  'ReadViewFailed',
  'PreviewPromptFailed',
  'ReadSwitchesFailed',
  'ReadDefinitionFailed',
  'ListDependentsFailed',
  'KindReadOnly',
  'CreateFailed',
  'ChainRolledBack',
  'NotTagged',
  'RemoveFailed',
  'TraceIdInvalid',
  'EventSeqInvalid',
  'NodePathInvalid',
  'TraceEventInvalid',
  'SessionIdInvalid',
  'ProfileNameInvalid',
  'MessageTextInvalid',
  'PauseIdInvalid',
  'ViewNameInvalid',
  'PromptSelectionInvalid',
  'TagInvalid',
  'DefinitionKindInvalid',
  'DefinitionPackInvalid',
  'DefinitionNameInvalid',
] as const;

/** ApiErrorCode is one of the codes of API_ERROR_CODES. */
export type ApiErrorCode = (typeof API_ERROR_CODES)[number];

/** chainFailureSchema says what happened to a chain of tagged copies that was refused: the definition refused, its code, what was removed again and what could not be. */
export const chainFailureSchema = z.strictObject({
  refused: z.string(),
  refusalCode: z.enum(API_ERROR_CODES),
  rolledBack: z.array(z.string()),
  stuck: z.array(z.string()),
  problems: z.array(z.string()).max(100).optional(),
});

/**
 * errorResponseSchema is the body of every non-2xx answer: the code, the code of the failure underneath it when
 * there is one (so the page can tell "the switch is off" from any other failure), and, for a refused chain, what it did.
 */
export const errorResponseSchema = z.strictObject({
  error: z.strictObject({
    code: z.enum(API_ERROR_CODES),
    cause: z.enum(API_ERROR_CODES).optional(),
    chain: chainFailureSchema.optional(),
    /** problems are the reasons the service gave for refusing a definition: about the definition, never a value of a user. */
    problems: z.array(z.string()).max(100).optional(),
  }),
});

/** ErrorResponse is the parsed body of a non-2xx answer. */
export type ErrorResponse = z.infer<typeof errorResponseSchema>;
