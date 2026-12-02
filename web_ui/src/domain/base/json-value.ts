// =============================================================================
// JSON VALUE
// =============================================================================

/** JsonValue is any value that survives JSON.stringify and JSON.parse: what the service sends and the page shows. */
export type JsonValue = null | boolean | number | string | readonly JsonValue[] | { readonly [key: string]: JsonValue };

/** JsonObject is a JsonValue that is an object: the body of a request. */
export type JsonObject = { readonly [key: string]: JsonValue };
