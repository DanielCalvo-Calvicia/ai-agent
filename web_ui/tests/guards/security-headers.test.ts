import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { API_CONTENT_SECURITY_POLICY, buildContentSecurityPolicy } from '@/composition-root/server/config/content-security-policy';

const root = resolve(__dirname, '..', '..');

describe('security headers', () => {
  it('gives pages a nonce policy with no inline scripts and only the own origin to connect to', () => {
    const policy = buildContentSecurityPolicy({ nonce: 'abc', development: false });
    expect(policy).toContain("script-src 'self' 'nonce-abc' 'strict-dynamic'");
    expect(policy).not.toMatch(/script-src[^;]*unsafe-inline/);
    expect(policy).toContain("connect-src 'self'");
    expect(policy).toContain("frame-ancestors 'none'");
  });

  it('gives the JSON API a policy that allows nothing', () => {
    expect(API_CONTENT_SECURITY_POLICY).toBe("default-src 'none'; frame-ancestors 'none'");
  });

  it('sets the API policy in next.config.ts and sends no HSTS header (the project runs on http://127.0.0.1)', () => {
    const config = readFileSync(join(root, 'next.config.ts'), 'utf8');
    expect(config).toContain('API_CONTENT_SECURITY_POLICY');
    expect(config).not.toContain('Strict-Transport-Security');
  });
});

describe('what the project does not have', () => {
  it('has no Dockerfile, no Kubernetes folder and no workflow of its own', () => {
    for (const name of ['Dockerfile', 'k8s', '.github']) {
      expect(existsSync(join(root, name)), name).toBe(false);
    }
  });
});
