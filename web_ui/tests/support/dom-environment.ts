import { JSDOM } from 'jsdom';

// A DOM for the component tests that is built by the test file itself instead of by vitest's `jsdom` environment.
// Vitest waits at most 60 s for a worker to start and loads that environment while it does; jsdom has thousands of
// files, so on a machine with a slow disk the wait runs out before the first test. Built here, the same jsdom loads
// while the test file is imported, which has no such limit. Import this file first in a test file that renders.

const dom = new JSDOM('<!doctype html><html><body></body></html>', { url: 'http://localhost/', pretendToBeVisual: true });
const window = dom.window as unknown as Record<string, unknown>;
const target = globalThis as unknown as Record<string, unknown>;

for (const key of Object.getOwnPropertyNames(dom.window)) {
  if (key in target && key !== 'window') continue;
  try {
    Object.defineProperty(target, key, { configurable: true, enumerable: true, get: () => window[key], set: (value: unknown) => void (window[key] = value) });
  } catch {
    // a key the runtime does not let us define is not needed by the tests
  }
}
Object.defineProperty(target, 'window', { configurable: true, value: dom.window });
Object.defineProperty(target, 'document', { configurable: true, value: dom.window.document });
Object.defineProperty(target, 'navigator', { configurable: true, value: dom.window.navigator });
target.IS_REACT_ACT_ENVIRONMENT = true;
