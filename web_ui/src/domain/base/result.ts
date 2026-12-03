// =============================================================================
// RESULT
// =============================================================================

/** Ok is the success branch of a Result. */
export interface Ok<T> {
  readonly ok: true;
  readonly value: T;
}

/** Err is the failure branch of a Result. */
export interface Err<E> {
  readonly ok: false;
  readonly error: E;
}

/** Result is the outcome of an operation that can fail with a typed error. */
export type Result<T, E> = Ok<T> | Err<E>;

/** ok wraps value in the success branch. */
export function ok<T>(value: T): Ok<T> {
  return { ok: true, value };
}

/** err wraps error in the failure branch. */
export function err<E>(error: E): Err<E> {
  return { ok: false, error };
}
