import { type AppError, problemsOf } from '@/domain/base/app-error';
import { API_ERROR_CODES, type ApiErrorCode, type ErrorResponse } from '@/contracts/api/v1/errors.contract';
import { jsonResponse } from '../response/json-response';

// =============================================================================
// ERROR MAPPING
// =============================================================================

const STATUS_BY_CODE: Readonly<Record<string, number>> = {
  InvalidRequest: 400,
  UserIdInvalid: 400,
  UsernameRequired: 400,
  InputsInvalid: 400,
  ProfileRequired: 400,
  TraceIdInvalid: 400,
  EventSeqInvalid: 400,
  NodePathInvalid: 400,
  TraceEventInvalid: 400,
  SessionIdInvalid: 400,
  ProfileNameInvalid: 400,
  MessageTextInvalid: 400,
  PauseIdInvalid: 400,
  ViewNameInvalid: 400,
  PromptSelectionInvalid: 400,
  TagInvalid: 400,
  DefinitionKindInvalid: 400,
  DefinitionPackInvalid: 400,
  DefinitionNameInvalid: 400,
  KindReadOnly: 400,
  NotTagged: 400,
  NoSession: 400,
  Unauthorized: 401,
  OriginNotAllowed: 403,
  NotFound: 404,
  SwitchOff: 404,
  PackNotFound: 404,
  MethodNotAllowed: 405,
  DefinitionExists: 409,
  ChainRolledBack: 409,
  AgentRejected: 422,
  PackReadOnly: 422,
  AgentUnreachable: 502,
  AgentAnswerInvalid: 502,
};

/** toApiErrorCode returns code when the contract lists it, and InternalError otherwise. */
export function toApiErrorCode(code: string): ApiErrorCode {
  return (API_ERROR_CODES as readonly string[]).includes(code) ? (code as ApiErrorCode) : 'InternalError';
}

/** statusForCode returns the HTTP status of a contract error code; anything else is 500. */
export function statusForCode(code: ApiErrorCode): number {
  return STATUS_BY_CODE[code] ?? 500;
}

function codeOf(value: unknown): string | undefined {
  return typeof value === 'object' && value !== null && typeof (value as { code?: unknown }).code === 'string' ? (value as { code: string }).code : undefined;
}

/** deepestCode returns the code of the failure at the bottom of the chain of causes, when it is not the error itself. */
function deepestCode(error: AppError): string | undefined {
  let current: unknown = error.cause;
  let found: string | undefined;
  while (codeOf(current) !== undefined) {
    found = codeOf(current);
    current = (current as { cause?: unknown }).cause;
  }
  return found === error.code ? undefined : found;
}

/** isChainFailure says whether a cause is what the chain of tagged copies leaves when one of them was refused. */
function chainOf(error: AppError): ErrorResponse['error']['chain'] {
  const cause = error.cause as { refused?: unknown; refusal?: unknown; rolledBack?: unknown; stuck?: unknown } | undefined;
  if (error.code !== 'ChainRolledBack' || cause === undefined || typeof cause.refused !== 'string') return undefined;
  const refusal = cause.refusal as AppError | undefined;
  const refusalCode = refusal === undefined ? 'InternalError' : toApiErrorCode(deepestCode(refusal) ?? refusal.code);
  const names = (value: unknown): string[] => (Array.isArray(value) ? value.filter((entry): entry is string => typeof entry === 'string') : []);
  const problems = refusal === undefined ? [] : problemsOf(refusal);
  return { refused: cause.refused, refusalCode, rolledBack: names(cause.rolledBack), stuck: names(cause.stuck), ...(problems.length > 0 ? { problems: [...problems] } : {}) };
}

/** describeError is the body of an error answer: the code, the code of the failure under it, and what a refused chain did. Never a message or a value of the service. */
export function describeError(error: AppError): ErrorResponse {
  const chain = chainOf(error);
  const cause = deepestCode(error);
  const problems = chain === undefined ? problemsOf(error) : [];
  return {
    error: {
      code: toApiErrorCode(error.code),
      ...(chain === undefined && cause !== undefined ? { cause: toApiErrorCode(cause) } : {}),
      ...(chain === undefined ? {} : { chain }),
      ...(problems.length > 0 ? { problems: [...problems] } : {}),
    },
  };
}

/**
 * errorResponse answers with the contract error body. The status is the one of the failure at the bottom of the
 * chain (a view whose switch is off is 404 whatever use case asked); detail goes to the logger, never to the browser.
 */
export function errorResponse(error: AppError | string, extraHeaders?: HeadersInit): Response {
  const body = describeError(typeof error === 'string' ? { code: error } : error);
  const status = statusForCode(body.error.cause ?? body.error.code);
  return jsonResponse(status, body, extraHeaders);
}
