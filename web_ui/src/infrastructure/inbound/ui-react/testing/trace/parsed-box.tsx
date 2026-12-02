import { useState } from 'react';
import type { ReactNode } from 'react';
import { testingMessages } from '../testing.messages';
import { hasParsedParts, parsedPieces, rawText } from './parsed-text';

const messages = testingMessages.parsed;

/** PARSED_COLOUR is the colour of everything the page changed to make it readable; the original text has none. */
const PARSED_COLOUR = 'text-red-600 dark:text-red-400';

/** ParsedText shows one value, raw (as the service sent it) or parsed (JSON opened, real line breaks, the changed parts in red). */
export function ParsedText({ value, parsed, testId }: Readonly<{ value: unknown; parsed: boolean; testId?: string }>) {
  const className = 'max-h-80 overflow-auto px-2 pb-2 text-xs whitespace-pre-wrap';
  if (!parsed) {
    return (
      <pre className={className} data-testid={testId} data-view="raw">
        {rawText(value)}
      </pre>
    );
  }
  return (
    <pre className={className} data-testid={testId} data-view="parsed">
      {parsedPieces(value).map((piece, index) => (
        <span key={index} className={piece.parsed ? PARSED_COLOUR : undefined} data-parsed={piece.parsed ? 'yes' : undefined}>
          {piece.text}
        </span>
      ))}
    </pre>
  );
}

/**
 * ParsedBox is a box with a title and a value: its title has a small checkbox, checked by default, that shows the value parsed
 * (and in red where it was changed) or, unchecked, exactly raw. A value with nothing to open has no checkbox.
 */
export function ParsedBox({ title, value, testId, open }: Readonly<{ title: ReactNode; value: unknown; testId?: string; open?: boolean }>) {
  const [parsed, setParsed] = useState(true);
  const canParse = hasParsedParts(value);
  return (
    <details className="rounded border bg-background/50" open={open}>
      <summary className="cursor-pointer px-2 py-1 text-sm">
        {title}
        {canParse ? (
          <label className="ml-3 inline-flex items-center gap-1 text-xs text-muted-foreground" onClick={(event) => event.stopPropagation()}>
            <input type="checkbox" checked={parsed} onChange={(event) => setParsed(event.target.checked)} aria-label={messages.checkbox} />
            <span className={parsed ? PARSED_COLOUR : undefined}>{messages.label}</span>
          </label>
        ) : null}
      </summary>
      <ParsedText value={value} parsed={canParse && parsed} testId={testId} />
    </details>
  );
}
