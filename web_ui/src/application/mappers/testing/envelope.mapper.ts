import type { JsonObject, JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// ENVELOPE MAPPER
// =============================================================================

// The envelope of the service is `action / status / status_code / message / data / timestamp`. The page reads a
// few fields of `data` to know the state of the session; everything else is shown untouched.

function isObject(value: JsonValue | undefined): value is JsonObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/** dataOf returns the `data` object of an envelope, or an empty object when there is none. */
export function dataOf(envelope: JsonValue): JsonObject {
  if (!isObject(envelope)) return {};
  const data = envelope.data;
  return isObject(data) ? data : {};
}

/** textOf returns a field of `data` when it is a text, or undefined. */
export function textOf(data: JsonObject, field: string): string | undefined {
  const value = data[field];
  return typeof value === 'string' ? value : undefined;
}

/** flagOf returns a field of `data` when it is true or false, or undefined. */
export function flagOf(data: JsonObject, field: string): boolean | undefined {
  const value = data[field];
  return typeof value === 'boolean' ? value : undefined;
}
