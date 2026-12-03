import { describe, expect, it } from 'vitest';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const root = resolve(__dirname, '..', '..');
const coreDirs = [join(root, 'src', 'domain'), join(root, 'src', 'application')];

function walk(dir: string): string[] {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

const files = coreDirs.flatMap((dir) => walk(dir)).map((file) => relative(root, file).replace(/\\/g, '/'));

describe('core file rules that tsc and dependency-cruiser cannot express', () => {
  it('contains no .tsx file (tsconfig.core.json compiles *.ts only)', () => {
    expect(files.filter((file) => file.endsWith('.tsx'))).toEqual([]);
  });

  it('has no technology name in a file or folder name (standard section 7.4)', () => {
    const technology = /(cognito|react|next|jose|jwe|jwt|shadcn|toast|http|rest|cookie|tailwind|radix)/i;
    expect(files.filter((file) => technology.test(file.slice('src/'.length)))).toEqual([]);
  });

  it('uses kebab-case file names', () => {
    const bad = files.filter((file) => !/^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9-]+)*\.ts$/.test(file.split('/').pop()!));
    expect(bad).toEqual([]);
  });
});

const source = (file: string) => readFileSync(join(root, file), 'utf8');
const exportedTypes = (file: string) => [...source(file).matchAll(/^export (?:type|interface|class) (\w+)/gm)].map((match) => match[1]);
const inFolder = (folder: RegExp) => files.filter((file) => folder.test(file));

describe('Go file patterns adapted to TypeScript (ADR-007)', () => {
  it('has no presentation folder in any core module', () => {
    expect(files.filter((file) => file.includes('/presentation/'))).toEqual([]);
  });

  it('declares at most one entity or value object per file', () => {
    const offenders = inFolder(/\/domain\/[^/]+\/(entities|value-objects)\//).filter((file) => exportedTypes(file).length > 1);
    expect(offenders).toEqual([]);
  });

  it('declares exactly one type per DTO file and one interface per port file', () => {
    const offenders = inFolder(/\/application\/(dtos|ports)\//).filter((file) => exportedTypes(file).length !== 1);
    expect(offenders).toEqual([]);
  });

  it('names DTO and port files and their types after the standard (<dto>.inbound|outbound.ts, <concept>.port.ts)', () => {
    const dtoFiles = inFolder(/\/application\/dtos\//);
    const portFiles = inFolder(/\/application\/ports\//);
    expect({
      dtoFileNames: dtoFiles.filter((file) => !/\.(inbound|outbound)\.ts$/.test(file)),
      portFileNames: portFiles.filter((file) => !/\.port\.ts$/.test(file)),
      dtoTypeNames: dtoFiles.filter((file) => !/(Inbound|Outbound)DTO$/.test(exportedTypes(file)[0] ?? '')),
      portTypeNames: portFiles.filter((file) => !/Port$/.test(exportedTypes(file)[0] ?? '')),
    }).toEqual({ dtoFileNames: [], portFileNames: [], dtoTypeNames: [], portTypeNames: [] });
  });

  it('shows the banner (80 columns of = or #) in every core file', () => {
    const banner = /^\/\/ (={77}|#{77})$/m;
    expect(files.filter((file) => !banner.test(source(file)))).toEqual([]);
  });

  it('creates error sentinels only in errors.ts (a fresh error value could never be matched by code identity)', () => {
    const offenders = files.filter(
      (file) => !file.includes('/domain/base/') && !file.endsWith('/errors.ts') && !file.includes('/application/errors/') && /createAppError\(/.test(source(file)),
    );
    expect(offenders).toEqual([]);
  });

  it('keeps regular expression constants of the domain in rules.ts', () => {
    const offenders = inFolder(/\/domain\/[^/]+\/(entities|value-objects|operations)\//).filter((file) => /^const \w+ = \//m.test(source(file)));
    expect(offenders).toEqual([]);
  });
});
