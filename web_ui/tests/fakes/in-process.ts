import { createDashboardServerContainer } from '@/composition-root/server/containers/dashboard.container';
import { createDefinitionsServerContainer } from '@/composition-root/server/containers/definitions.container';
import { createTestingServerContainer } from '@/composition-root/server/containers/testing.container';
import { createTraceServerContainer } from '@/composition-root/server/containers/trace.container';
import type { ServerEnv } from '@/composition-root/server/config/env.server';
import type { RouteHandler } from '@/infrastructure/inbound/api-http/helpers/handler-options';
import { FakeLogger, FakeClock, FakeIds } from './ports';
import { ADMIN_TOKEN, FakeAgent, type FakeAgentOptions } from './fake-agent';

// The web server's handlers wired to a fake service, and a `fetch` that serves the browser's requests with them in process.

export const ORIGIN = 'http://web.test';

export function envOf(overrides: Partial<ServerEnv> = {}): ServerEnv {
  return { agentBaseUrl: 'http://agent.test', adminToken: ADMIN_TOKEN, allowProduction: false, production: false, ...overrides };
}

export function serverOf(agentOptions: FakeAgentOptions = {}, envOverrides: Partial<ServerEnv> = {}) {
  const agent = new FakeAgent(agentOptions);
  const logger = new FakeLogger();
  const overrides = { env: envOf(envOverrides), fetch: agent.fetch, logger, clock: new FakeClock(100), ids: new FakeIds() };
  const testing = createTestingServerContainer(overrides);
  const trace = createTraceServerContainer(overrides);
  const dashboard = createDashboardServerContainer(overrides);
  const definitions = createDefinitionsServerContainer(overrides);
  return { agent, logger, testing, trace, dashboard, definitions };
}

export type Server = ReturnType<typeof serverOf>;

/** route finds the handler that serves a method and a path, like the Next route files do; undefined means a 404 of the web server. */
export function route(server: Server, method: string, pathname: string): RouteHandler | undefined {
  const p = pathname;
  const is = (pattern: RegExp, allowed: string) => pattern.test(p) && allowed.split(',').includes(method);
  if (is(/^\/api\/v1\/switches$/, 'GET')) return server.dashboard.switches;
  if (is(/^\/api\/v1\/sessions\/start$/, 'POST')) return server.testing.startSession;
  if (is(/^\/api\/v1\/sessions\/message$/, 'POST')) return server.testing.sendMessage;
  if (is(/^\/api\/v1\/sessions\/end$/, 'POST')) return server.testing.endSession;
  if (is(/^\/api\/v1\/dashboard\/prompt-preview$/, 'GET')) return server.dashboard.previewPrompt;
  if (is(/^\/api\/v1\/dashboard\/[^/]+$/, 'GET')) return server.dashboard.readView;
  if (is(/^\/api\/v1\/traces$/, 'GET')) return server.trace.listTraces;
  if (is(/^\/api\/v1\/traces$/, 'DELETE')) return server.trace.forgetTraces;
  if (is(/^\/api\/v1\/traces\/[^/]+$/, 'GET')) return server.trace.readTrace;
  if (is(/^\/api\/v1\/traces\/[^/]+$/, 'DELETE')) return server.trace.forgetTrace;
  if (is(/^\/api\/v1\/traces\/[^/]+\/stream$/, 'GET')) return server.trace.followTrace;
  if (is(/^\/api\/v1\/definitions\/[^/]+\/[^/]+$/, 'GET')) return server.definitions.listNames;
  if (is(/^\/api\/v1\/definitions\/[^/]+\/[^/]+$/, 'POST')) return server.definitions.createTagged;
  if (is(/^\/api\/v1\/definitions\/[^/]+\/[^/]+\/[^/]+$/, 'GET')) return server.definitions.readDefinition;
  if (is(/^\/api\/v1\/definitions\/[^/]+\/[^/]+\/[^/]+$/, 'DELETE')) return server.definitions.removeTagged;
  if (is(/^\/api\/v1\/definitions\/[^/]+\/[^/]+\/[^/]+\/dependents$/, 'GET')) return server.definitions.listDependents;
  return undefined;
}

/** inProcessFetch is the browser's `fetch`: every request goes to the handler of its route, with no network. */
export function inProcessFetch(server: Server): typeof fetch {
  return async (input, init) => {
    const request = new Request(new URL(String(input), ORIGIN), { ...init, headers: { 'Sec-Fetch-Site': 'same-origin', ...(init?.headers as Record<string, string> | undefined) } });
    const handler = route(server, request.method, new URL(request.url).pathname);
    if (handler === undefined) return new Response('Not found', { status: 404 });
    return handler(request);
  };
}

export function postJson(path: string, body: unknown, headers: Record<string, string> = {}): Request {
  return new Request(`${ORIGIN}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Sec-Fetch-Site': 'same-origin', ...headers }, body: JSON.stringify(body) });
}

export function get(path: string, headers: Record<string, string> = {}): Request {
  return new Request(`${ORIGIN}${path}`, { method: 'GET', headers });
}

export function del(path: string, headers: Record<string, string> = {}): Request {
  return new Request(`${ORIGIN}${path}`, { method: 'DELETE', headers: { 'Sec-Fetch-Site': 'same-origin', ...headers } });
}
