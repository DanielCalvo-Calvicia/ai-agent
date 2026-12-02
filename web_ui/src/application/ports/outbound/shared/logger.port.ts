// =============================================================================
// LOGGER PORT
// =============================================================================

/**
 * LoggerPort records what happened. It receives an event name and small facts (a code, a count, a duration);
 * it never receives a request body, a response body, a header or a token, and its field type cannot hold an object.
 */
export interface LoggerPort {
  info(event: string, fields?: Readonly<Record<string, string | number | boolean>>): void;
  warn(event: string, fields?: Readonly<Record<string, string | number | boolean>>): void;
  error(event: string, fields?: Readonly<Record<string, string | number | boolean>>): void;
}
