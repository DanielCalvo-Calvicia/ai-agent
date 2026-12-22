import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

// A fake of the service for the tests of the adapters, the handlers and the browser clients. Its answers are the
// recordings of the real service app (tests/contracts/recorded): real files, scripted models, no real model.

const RECORDED = resolve(__dirname, '..', 'contracts', 'recorded');

export interface Recorded {
  readonly status: number;
  readonly json: unknown;
}

export function recorded(name: string): Recorded {
  return JSON.parse(readFileSync(join(RECORDED, `${name}.json`), 'utf8')) as Recorded;
}

export function recordedText(name: string): string {
  return readFileSync(join(RECORDED, name), 'utf8');
}

export const ADMIN_TOKEN = 'a-secret-admin-token';
export const TRACE_ID = '3f2b8c1e-0000-4000-8000-000000000001';

export interface SeenRequest {
  readonly method: string;
  readonly path: string;
  readonly authorization: string | null;
  readonly ifNoneMatch: string | null;
  readonly lastEventId: string | null;
  readonly body: unknown;
}

export interface FakeAgentOptions {
  /** switches says which internal groups exist; a group that is off answers like a route that is not there. */
  readonly switches?: { dashboard: boolean; traces: boolean; admin: boolean; docs: boolean };
  /** down makes every call fail like a service that is not running. */
  readonly down?: boolean;
  /** definitions the admin routes start with, as `<kind>/<name>` (all in the pack `default`). */
  readonly existing?: readonly string[];
}

/** PACKS are the packs the fake service has; any other is a PACK_NOT_FOUND. */
export const PACKS = ['default', 'dynamics', 'robot'];

/** READ_ONLY_PACKS are the packs the fake service has installed as a package: a write to one is a PACK_READ_ONLY. */
export const READ_ONLY_PACKS = ['robot'];

const NOT_THERE = { status: 404, json: { detail: 'Not Found' } };

/** refusal is a refusal of the service inside a 200: `success: false` with the error code. */
function refusal(code: string): Recorded {
  return { status: 200, json: { action: 'x', status: 'error', status_code: 200, message: code, timestamp: 0, data: { success: false, message: code, error_code: code, version: 1, problems: [], names: [], content: null, status: null } } };
}

function reply(source: Recorded): Response {
  return new Response(JSON.stringify(source.json), { status: source.status, headers: { 'Content-Type': 'application/json' } });
}

/** FakeAgent is a `fetch` that answers like the service and remembers what it was asked. */
export class FakeAgent {
  readonly seen: SeenRequest[] = [];
  readonly created = new Map<string, unknown>();
  readonly removed: string[] = [];
  readonly switches: { dashboard: boolean; traces: boolean; admin: boolean; docs: boolean };
  down: boolean;
  /** dependents answers the dependents route by `<kind>/<name>`; without an entry the recorded answer is used. */
  readonly dependents = new Map<string, string[]>();
  /** refuseCreate makes a create of these `<kind>/<name>` (in any pack) fail with a 422 of the service. */
  readonly refuseCreate = new Set<string>();
  /** streamBody replaces the stream of a message with a body the test controls. */
  streamBody: ReadableStream<Uint8Array> | undefined;
  private readonly existing: Set<string>;

  constructor(options: FakeAgentOptions = {}) {
    this.switches = options.switches ?? { dashboard: true, traces: true, admin: true, docs: true };
    this.down = options.down ?? false;
    this.existing = new Set(options.existing ?? ['profile/chat', 'profile/default', 'flow/conversation']);
  }

  readonly fetch: typeof fetch = async (input, init) => {
    if (this.down) throw new TypeError('fetch failed');
    const url = new URL(String(input), 'http://agent.test');
    const headers = new Headers(init?.headers);
    const body = typeof init?.body === 'string' ? (JSON.parse(init.body) as unknown) : undefined;
    const method = init?.method ?? 'GET';
    const path = `${url.pathname}${url.search}`;
    this.seen.push({ method, path, authorization: headers.get('authorization'), ifNoneMatch: headers.get('if-none-match'), lastEventId: headers.get('last-event-id'), body });
    return this.answer(method, url, headers, body);
  };

  private answer(method: string, url: URL, headers: Headers, body: unknown): Response {
    const path = url.pathname;
    if (path === '/health') return reply(recorded('health'));
    if (path === '/session/start') return reply(recorded('session-start'));
    if (path === '/session/message') return reply(recorded('session-message'));
    if (path === '/session/end') return reply(recorded('session-end'));
    if (path === '/openapi.json') return reply(this.switches.docs ? { status: 200, json: { openapi: '3.1.0' } } : NOT_THERE);

    const group = path.startsWith('/internal/dashboard') ? 'dashboard' : path.startsWith('/internal/traces') ? 'traces' : path.startsWith('/admin') ? 'admin' : undefined;
    if (group === undefined) return reply(NOT_THERE);
    if (!this.switches[group]) return reply(NOT_THERE);
    if (headers.get('authorization') !== `Bearer ${ADMIN_TOKEN}`) return reply(recorded('admin-wrong-token'));
    if (group === 'dashboard') return this.dashboard(path, url);
    if (group === 'traces') return this.traces(method, path, url);
    return this.admin(method, path, body, headers);
  }

  private dashboard(path: string, url: URL): Response {
    if (path === '/internal/dashboard/prompts/preview') return reply(recorded('dashboard-prompt-preview'));
    const parts = path.split('/').filter(Boolean);
    const view = parts[2];
    if (parts.length === 4 && view === 'profiles') return reply(recorded('dashboard-profile-entry'));
    if (parts.length === 3) {
      const found = (() => {
        try {
          return recorded(`dashboard-${view}`);
        } catch {
          return undefined;
        }
      })();
      if (found !== undefined) return reply(found);
    }
    void url;
    return reply({ status: 404, json: { action: 'x', status: 'error', status_code: 404, message: 'No such view.', timestamp: 0, data: null } });
  }

  private traces(method: string, path: string, url: URL): Response {
    const parts = path.split('/').filter(Boolean);
    if (method === 'DELETE') return reply(recorded('traces-forget-one'));
    if (parts.length === 2) return reply(recorded('traces-list'));
    if (parts[2] !== TRACE_ID) return reply({ status: 404, json: { action: 'read_trace', status: 'error', status_code: 404, message: 'No such trace.', timestamp: 0, data: null } });
    if (parts[3] === 'stream') {
      const stream = this.streamBody ?? new Response(recordedText('trace-stream.txt')).body;
      return new Response(stream, { status: 200, headers: { 'Content-Type': 'text/event-stream' } });
    }
    const after = Number(url.searchParams.get('after') ?? '0');
    const full = recorded('trace-events');
    const data = (full.json as { data: { events: { seq: number }[] } }).data;
    const events = data.events.filter((event) => event.seq > after);
    return reply({ status: 200, json: { ...(full.json as object), data: { ...data, events } } });
  }

  private admin(method: string, path: string, body: unknown, headers: Headers): Response {
    const segments = path.split('/').filter(Boolean).slice(1).map((part) => decodeURIComponent(part));
    // `/admin/prices/...` is the price list of the providers (no pack); `/admin/definitions/{pack}/{kind}/...` is a definition of a pack (ADR-025).
    const prices = segments[0] === 'prices';
    const pack = prices ? '' : segments[1];
    const kind = prices ? 'price_list' : segments[2];
    const rest = prices ? segments.slice(1) : segments.slice(3);
    if (!prices && (segments[0] !== 'definitions' || pack === undefined || kind === undefined)) return reply(NOT_THERE);
    if (!prices && !PACKS.includes(pack)) return reply(refusal('PACK_NOT_FOUND'));
    if (!prices && method !== 'GET' && READ_ONLY_PACKS.includes(pack)) return reply(refusal('PACK_READ_ONLY'));
    if (rest.length === 0) return reply(recorded('admin-list-profile'));
    if (rest[rest.length - 1] === 'dependents') {
      const names = this.dependents.get(`${kind}/${rest.slice(0, -1).join('/')}`);
      if (names === undefined) return reply(recorded('admin-dependents'));
      const base = recorded('admin-dependents');
      const data = (base.json as { data: object }).data;
      return reply({ status: 200, json: { ...(base.json as object), data: { ...data, names } } });
    }
    const name = rest.join('/');
    const key = `${kind}/${name}`;
    if (method === 'GET') {
      if (kind === 'prompt') return reply(recorded('admin-read-prompt'));
      if (this.existing.has(key) || this.created.has(key)) return reply(recorded('admin-read-profile'));
      return reply({ status: 404, json: { action: 'read_definition', status: 'error', status_code: 404, message: 'no', timestamp: 0, data: { success: false, error_code: 'DEFINITION_NOT_FOUND', message: 'no' } } });
    }
    if (method === 'PUT') {
      if (this.refuseCreate.has(key)) return reply({ status: 422, json: { action: 'upsert_definition', status: 'error', status_code: 422, message: 'refused', timestamp: 0, data: { success: false, message: 'refused', error_code: 'INVALID_DEFINITION', version: 1, problems: ['the definition is not valid', 'flow `x` does not exist'], names: [], content: null, status: null } } });
      if (headers.get('if-none-match') === '*' && (this.existing.has(key) || this.created.has(key))) return reply(recorded('admin-create-exists'));
      this.created.set(key, (body as { content: unknown }).content);
      return reply(recorded('admin-create'));
    }
    this.removed.push(key);
    this.created.delete(key);
    return reply(recorded('admin-remove'));
  }
}
