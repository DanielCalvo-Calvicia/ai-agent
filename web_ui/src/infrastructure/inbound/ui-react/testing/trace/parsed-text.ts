// =============================================================================
// PARSED TEXT
// =============================================================================

/**
 * Piece is a run of the text a box shows. `parsed` is true where the page changed the original to make it readable:
 * a text that held JSON was opened into its structure, and a text with line breaks is shown on real lines.
 */
export interface Piece {
  readonly text: string;
  readonly parsed: boolean;
}

const STEP = '  ';

function padding(level: number): string {
  return STEP.repeat(level);
}

/** openedJson returns the structure inside a text that is a JSON object or array, or undefined when the text is not one. */
function openedJson(text: string): unknown {
  const trimmed = text.trim();
  const isObject = trimmed.startsWith('{') && trimmed.endsWith('}');
  const isArray = trimmed.startsWith('[') && trimmed.endsWith(']');
  const isQuoted = trimmed.length > 1 && trimmed.startsWith('"') && trimmed.endsWith('"');
  if (!isObject && !isArray && !isQuoted) return undefined;
  try {
    const opened = JSON.parse(trimmed) as unknown;
    // A quoted text is a JSON text that was encoded twice: it is opened only when what is inside is again a text.
    return isQuoted && typeof opened !== 'string' ? undefined : opened;
  } catch {
    return undefined;
  }
}

function addText(pieces: Piece[], text: string, parsed: boolean): void {
  pieces.push({ text, parsed });
}

function addString(pieces: Piece[], text: string, level: number, parsed: boolean): void {
  // Always tried, at any depth: a text inside an opened JSON can hold JSON again, and so on.
  const opened = openedJson(text);
  if (opened !== undefined) {
    addValue(pieces, opened, level, true);
    return;
  }
  if (!text.includes('\n')) {
    addText(pieces, JSON.stringify(text), parsed);
    return;
  }
  // A text with line breaks is shown on its own lines, indented, instead of with `\n` inside quotes.
  addText(pieces, '|', true);
  for (const line of text.split('\n')) {
    addText(pieces, `\n${padding(level + 1)}${line}`, true);
  }
}

function addValue(pieces: Piece[], value: unknown, level: number, parsed: boolean): void {
  if (typeof value === 'string') {
    addString(pieces, value, level, parsed);
    return;
  }
  if (Array.isArray(value)) {
    if (value.length === 0) {
      addText(pieces, '[]', parsed);
      return;
    }
    addText(pieces, '[', parsed);
    for (const item of value) {
      addText(pieces, `\n${padding(level + 1)}`, parsed);
      addValue(pieces, item, level + 1, parsed);
    }
    addText(pieces, `\n${padding(level)}]`, parsed);
    return;
  }
  if (typeof value === 'object' && value !== null) {
    const entries = Object.entries(value as Record<string, unknown>);
    if (entries.length === 0) {
      addText(pieces, '{}', parsed);
      return;
    }
    addText(pieces, '{', parsed);
    for (const [key, entry] of entries) {
      addText(pieces, `\n${padding(level + 1)}${JSON.stringify(key)}: `, parsed);
      addValue(pieces, entry, level + 1, parsed);
    }
    addText(pieces, `\n${padding(level)}}`, parsed);
    return;
  }
  addText(pieces, JSON.stringify(value) ?? 'null', parsed);
}

/**
 * parsedPieces writes a JSON value the way a person reads it: a text that holds JSON (a prompt, a raw model answer) is opened into
 * its structure, even inside another one, and a text with line breaks (a prompt, a tool answer) is shown on real lines.
 * The pieces that were changed are marked, so the page can colour them; the rest is the original.
 */
export function parsedPieces(value: unknown): readonly Piece[] {
  const pieces: Piece[] = [];
  addValue(pieces, value, 0, false);
  return pieces;
}

/** rawText is the value exactly as the service sent it, one JSON text. */
export function rawText(value: unknown): string {
  return JSON.stringify(value, null, 2) ?? 'null';
}

/** hasParsedParts says whether showing the value parsed changes anything, so a box with nothing to open has no switch. */
export function hasParsedParts(value: unknown): boolean {
  return parsedPieces(value).some((piece) => piece.parsed);
}
