import '../../support/dom-environment';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { ParsedBox } from '@/infrastructure/inbound/ui-react/testing/trace/parsed-box';
import { hasParsedParts, parsedPieces, rawText } from '@/infrastructure/inbound/ui-react/testing/trace/parsed-text';

afterEach(cleanup);

const prompt = JSON.stringify([{ role: 'system', content: 'line one\nline two' }, { role: 'user', content: 'hola' }]);
const modelAnswer = { raw_answer: '{"intent": {"primary": "information_request"}}', outcome: 'ok' };
const toolAnswer = { tool: 'customer_orders', answer: 'returned: 2\ntotal: 2\nA | B\n1 | 2', outcome: 'ok' };

function redText(pieces: readonly { text: string; parsed: boolean }[]): string {
  return pieces
    .filter((piece) => piece.parsed)
    .map((piece) => piece.text)
    .join('');
}

describe('parsedPieces', () => {
  it('opens a prompt that is a JSON text into its messages, with the line breaks on real lines, all marked as parsed', () => {
    const red = redText(parsedPieces({ prompt }));
    expect(red).toContain('"role": "system"');
    expect(red).toMatch(/\n +line one\n +line two/);
    expect(red).not.toContain('\\n');
  });

  it('opens a raw model answer into its structure and keeps the plain fields as they were', () => {
    const pieces = parsedPieces(modelAnswer);
    expect(redText(pieces)).toContain('"primary": "information_request"');
    expect(pieces.filter((piece) => !piece.parsed).map((piece) => piece.text).join('')).toContain('"outcome": "ok"');
  });

  it('opens JSON inside JSON inside JSON, at any depth, also when a text was encoded twice', () => {
    const inner = JSON.stringify({ deep: JSON.stringify({ deeper: JSON.stringify([1, { last: 'x' }]) }) });
    const twice = JSON.stringify(JSON.stringify({ twice: 'yes' }));
    const text = parsedPieces({ outer: JSON.stringify({ middle: inner }), twice })
      .map((piece) => piece.text)
      .join('');
    expect(text).toContain('"last": "x"');
    expect(text).toContain('"twice": "yes"');
    expect(text).not.toContain('\\"');
  });

  it('shows a tool answer with line breaks on real lines, and leaves a text that is not JSON alone', () => {
    expect(redText(parsedPieces(toolAnswer))).toContain('returned: 2\n');
    expect(parsedPieces({ a: '{not json', b: 'plain' }).some((piece) => piece.parsed)).toBe(false);
  });

  it('has nothing to parse in a value of plain short texts, numbers and nulls', () => {
    const plain = { a: 'hola', n: 3, nothing: null, list: [true, 'x'], empty: {}, none: [] };
    expect(hasParsedParts(plain)).toBe(false);
    expect(parsedPieces(plain).map((piece) => piece.text).join('')).toContain('"empty": {}');
    expect(rawText(plain)).toBe(JSON.stringify(plain, null, 2));
  });
});

describe('ParsedBox', () => {
  it('is parsed by default, shows the changed parts in red, and shows exactly the raw JSON when unchecked', () => {
    render(<ParsedBox title="Model answer" value={modelAnswer} testId="box" open />);
    const box = screen.getByTestId('box');
    expect(box.getAttribute('data-view')).toBe('parsed');
    expect(box.querySelector('[data-parsed="yes"]')?.className).toContain('text-red');
    fireEvent.click(screen.getByRole('checkbox', { name: /parsed/i }));
    expect(box.getAttribute('data-view')).toBe('raw');
    expect(box.textContent).toBe(rawText(modelAnswer));
    expect(box.querySelector('[data-parsed="yes"]')).toBeNull();
  });

  it('has no checkbox when there is nothing to parse', () => {
    render(<ParsedBox title="Ended" value={{ status: 'ok', duration_ms: 3 }} testId="box" open />);
    expect(screen.queryByRole('checkbox')).toBeNull();
    expect(screen.getByTestId('box').getAttribute('data-view')).toBe('raw');
  });
});
