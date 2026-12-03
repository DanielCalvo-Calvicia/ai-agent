import type { LoggerPort } from '@/application/public/shared';

// =============================================================================
// CONSOLE LOGGER
// =============================================================================

type Fields = Readonly<Record<string, string | number | boolean>>;

/** ConsoleLogger writes one JSON line per event: the event name and small facts, never a body, a header or a token. */
export class ConsoleLogger implements LoggerPort {
  constructor(private readonly write: (line: string) => void = (line) => console.log(line)) {}

  info(event: string, fields: Fields = {}): void {
    this.line('info', event, fields);
  }

  warn(event: string, fields: Fields = {}): void {
    this.line('warn', event, fields);
  }

  error(event: string, fields: Fields = {}): void {
    this.line('error', event, fields);
  }

  private line(level: string, event: string, fields: Fields): void {
    this.write(JSON.stringify({ level, event, ...fields }));
  }
}
