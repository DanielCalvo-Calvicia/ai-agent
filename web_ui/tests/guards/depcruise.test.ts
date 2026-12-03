import { beforeAll, describe, expect, it } from 'vitest';
import { spawnSync } from 'node:child_process';
import { join, resolve } from 'node:path';

const root = resolve(__dirname, '..', '..');
const fixtureRoot = join(__dirname, 'fixtures', 'depcruise');
const cli = join(root, 'node_modules', 'dependency-cruiser', 'bin', 'dependency-cruiser.mjs');

interface Violation {
  rule: { name: string };
  from: string;
  to: string;
}

let violations: Violation[] = [];

function violatedBy(file: string): string[] {
  return violations.filter((v) => v.from === `src/${file}`).map((v) => v.rule.name);
}

beforeAll(() => {
  const run = spawnSync(
    process.execPath,
    [cli, 'src', '--config', join(root, 'config', 'dependency-cruiser.cjs'), '-T', 'json'],
    { cwd: fixtureRoot, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 },
  );
  const report = JSON.parse(run.stdout);
  violations = report.summary.violations;
}, 120_000);

describe('.dependency-cruiser.cjs rules fire on deliberate violations', () => {
  const cases: Array<[string, string, string]> = [
    ['the domain imports a framework (value import)', 'domain/trace/imports-react.ts', 'domain-imports-only-domain'],
    ['the domain imports a framework (type-only import)', 'domain/trace/imports-react-type.ts', 'domain-imports-only-domain'],
    ['the domain imports a Node built-in', 'domain/trace/imports-node.ts', 'domain-imports-only-domain'],
    ['the domain imports an adapter through the alias', 'domain/trace/imports-adapter.ts', 'domain-imports-only-domain'],
    ['a domain area imports another area', 'domain/trace/imports-other-area.ts', 'domain-areas-are-independent'],
    ['the application imports a framework', 'application/services/trace/imports-framework.ts', 'application-imports-only-domain-and-application'],
    ['the application imports an adapter', 'application/services/trace/imports-adapter.ts', 'application-imports-only-domain-and-application'],
    ['an application area imports the internals of another area', 'application/services/trace/imports-other-area-internals.ts', 'application-areas-talk-through-public'],
    ['an application area imports the domain of another area', 'application/services/trace/imports-other-domain-internals.ts', 'application-uses-own-domain-area'],
    ['contracts import the internal layers', 'contracts/api/v1/imports-internal.ts', 'contracts-are-leaf'],
    ['an outbound adapter imports a sibling adapter of its area', 'infrastructure/outbound/trace/trace-store/imports-sibling-adapter.ts', 'outbound-adapters-do-not-import-each-other'],
    ['an outbound adapter imports an adapter of another area', 'infrastructure/outbound/testing/testing-repository/imports-other-context.ts', 'outbound-adapters-do-not-import-each-other'],
    ['outbound _shared imports an area', 'infrastructure/outbound/_shared/gateway/imports-context.ts', 'outbound-adapters-do-not-import-each-other'],
    ['ui imports an outbound adapter', 'infrastructure/inbound/ui-react/screens/imports-outbound.tsx', 'ui-never-imports-outbound'],
    ['an entry point imports an outbound adapter', 'app/page.tsx', 'app-imports-no-outbound'],
    ['legacy code outside the composition root imports an adapter', 'hooks/use-thing.ts', 'only-composition-root-imports-infrastructure'],
    ['an adapter reaches into domain internals', 'infrastructure/inbound/ui-react/screens/imports-domain-internals.tsx', 'outside-uses-public-barrels'],
    ['an import cycle', 'domain/trace/cycle-a.ts', 'no-circular'],
  ];

  it.each(cases)('%s', (_label, file, rule) => {
    expect(violatedBy(file)).toContain(rule);
  });

  it.each([
    'domain/trace/clean.ts',
    'domain/trace/imports-base.ts',
    'application/services/trace/imports-own-domain.ts',
    'application/services/trace/imports-other-area-public.ts',
    'contracts/api/v1/imports-zod.ts',
    'infrastructure/inbound/ui-react/screens/imports-own-design-system.tsx',
    'infrastructure/inbound/ui-react/screens/imports-base.tsx',
    'infrastructure/outbound/trace/trace-store/imports-public-barrel.ts',
    'infrastructure/outbound/trace/trace-store/imports-own-helpers.ts',
    'infrastructure/outbound/trace/trace-store/imports-shared.ts',
    'composition-root/server/container.ts',
  ])('allows %s', (file) => {
    expect(violatedBy(file)).toEqual([]);
  });
});
