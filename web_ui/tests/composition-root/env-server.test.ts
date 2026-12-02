import { describe, expect, it } from 'vitest';
import { readServerEnv, ServerConfigError } from '@/composition-root/server/config/env.server';
import { shouldAnswerNotFound } from '@/composition-root/server/config/production-guard';

const local = { AI_AGENT_BASE_URL: 'http://127.0.0.1:7998' };

describe('readServerEnv', () => {
  it('reads a local agent URL and keeps the token apart', () => {
    const env = readServerEnv({ ...local, AI_AGENT_ADMIN_TOKEN: ' secret ' });
    expect(env).toEqual({ agentBaseUrl: 'http://127.0.0.1:7998', adminToken: 'secret', allowProduction: false, production: false });
  });

  it('treats an empty token as not set', () => {
    expect(readServerEnv({ ...local, AI_AGENT_ADMIN_TOKEN: '  ' }).adminToken).toBeUndefined();
  });

  it.each(['http://localhost:7998', 'http://[::1]:7998', 'http://agent.localhost:7998'])('accepts the local address %s', (url) => {
    expect(readServerEnv({ AI_AGENT_BASE_URL: url }).agentBaseUrl).toBe(new URL(url).origin);
  });

  it.each([undefined, '', 'not a url', 'ftp://127.0.0.1', 'http://user:pw@127.0.0.1', 'http://127.0.0.1/path', 'http://127.0.0.1/?q=1', 'https://agent.example.com'])(
    'refuses AI_AGENT_BASE_URL = %s and names only the variable',
    (url) => {
      try {
        readServerEnv({ AI_AGENT_BASE_URL: url });
        expect.unreachable();
      } catch (error) {
        expect(error).toBeInstanceOf(ServerConfigError);
        expect((error as ServerConfigError).variables).toEqual(['AI_AGENT_BASE_URL']);
        expect((error as Error).message).not.toContain('example.com');
      }
    },
  );

  it('accepts a remote agent only with WEB_UI_ALLOW_REMOTE_AGENT=1', () => {
    const remote = { AI_AGENT_BASE_URL: 'https://agent.example.com' };
    expect(() => readServerEnv(remote)).toThrow(ServerConfigError);
    expect(readServerEnv({ ...remote, WEB_UI_ALLOW_REMOTE_AGENT: '1' }).agentBaseUrl).toBe('https://agent.example.com');
    expect(() => readServerEnv({ ...remote, WEB_UI_ALLOW_REMOTE_AGENT: 'true' })).toThrow(ServerConfigError);
  });

  it('reads the production switches', () => {
    const env = readServerEnv({ ...local, NODE_ENV: 'production', WEB_UI_ALLOW_PRODUCTION: '1' });
    expect(env.production).toBe(true);
    expect(env.allowProduction).toBe(true);
  });
});

describe('shouldAnswerNotFound', () => {
  it('answers 404 in production unless WEB_UI_ALLOW_PRODUCTION=1', () => {
    expect(shouldAnswerNotFound({ NODE_ENV: 'production' })).toBe(true);
    expect(shouldAnswerNotFound({ NODE_ENV: 'production', WEB_UI_ALLOW_PRODUCTION: 'yes' })).toBe(true);
    expect(shouldAnswerNotFound({ NODE_ENV: 'production', WEB_UI_ALLOW_PRODUCTION: '1' })).toBe(false);
  });

  it('answers normally in development and test', () => {
    expect(shouldAnswerNotFound({ NODE_ENV: 'development' })).toBe(false);
    expect(shouldAnswerNotFound({})).toBe(false);
  });
});
