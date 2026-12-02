// =============================================================================
// APP ERROR
// =============================================================================

/**
 * AppError is the error shape shared by every layer. code is the stable identity
 * callers branch on; cause keeps the underlying failure and is never shown to users.
 */
export interface AppError {
  readonly code: string;
  readonly cause?: unknown;
  /** problems are the reasons the service gave for refusing a definition (what is wrong with it, never a value of a user); empty when it gave none. */
  readonly problems?: readonly string[];
}

/** createAppError builds an AppError with the given code and an optional cause. */
export function createAppError(code: string, cause?: unknown): AppError {
  return cause === undefined ? { code } : { code, cause };
}

/**
 * joinErrors wraps cause in an error of the given context, so the caller sees the
 * use-case code while the original error stays reachable through cause.
 */
export function joinErrors(context: AppError, cause: AppError): AppError {
  return { code: context.code, cause };
}

/** isAppError reports whether value has the AppError shape. */
export function isAppError(value: unknown): value is AppError {
  return typeof value === 'object' && value !== null && typeof (value as { code?: unknown }).code === 'string';
}

/** problemsOf returns the problems of the error or of the first error under it that has some. */
export function problemsOf(error: AppError): readonly string[] {
  let current: unknown = error;
  while (isAppError(current)) {
    if (current.problems !== undefined && current.problems.length > 0) return current.problems;
    current = current.cause;
  }
  return [];
}

/** rootCode returns the code of the failure at the bottom of the chain of causes (the error's own code when it has none): the one a screen finds words for. */
export function rootCode(error: AppError): string {
  let code = error.code;
  let current: unknown = error.cause;
  while (isAppError(current)) {
    code = current.code;
    current = current.cause;
  }
  return code;
}

/** isCausedBy reports whether error, or any error it wraps through cause, is the sentinel (compared by code). */
export function isCausedBy(error: AppError, sentinel: AppError): boolean {
  let current: unknown = error;
  while (isAppError(current)) {
    if (current.code === sentinel.code) return true;
    current = current.cause;
  }
  return false;
}
