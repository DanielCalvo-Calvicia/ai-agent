import { describe, expect, it } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const root = resolve(__dirname, '..', '..');
const tsc = join(root, 'node_modules', 'typescript', 'bin', 'tsc');

function compile(fixture: string) {
  const dir = mkdtempSync(join(tmpdir(), 'core-guard-'));
  const config = join(dir, 'tsconfig.json');
  writeFileSync(
    config,
    JSON.stringify({
      extends: join(root, 'config', 'tsconfig.core.json'),
      include: [join(root, 'tests', 'guards', 'fixtures', fixture)],
    }),
  );
  const run = spawnSync(process.execPath, [tsc, '-p', config], { encoding: 'utf8' });
  return `${run.stdout}${run.stderr}`;
}

describe('tsconfig.core.json', () => {
  it('rejects browser and Node globals inside core', () => {
    const output = compile('core-violations.ts');
    for (const name of ['console', 'fetch', 'window', 'document', 'process', 'setTimeout', 'localStorage', 'crypto']) {
      expect(output, `expected ${name} to be rejected`).toContain(`Cannot find name '${name}'`);
    }
  }, 180_000);

  it('does not reject ES2022 builtins (Date is allowed by tsc; the no-Date rule is enforced by eslint)', () => {
    const output = compile('core-violations.ts');
    expect(output).not.toContain(`Cannot find name 'Date'`);
  }, 180_000);
});
