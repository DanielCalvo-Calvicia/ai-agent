import { describe, expect, it } from 'vitest';
import type { EventSourceLike } from '@/infrastructure/outbound/trace/trace-stream/event-source.adapter';
import { EventSourceTraceStream } from '@/infrastructure/outbound/trace/trace-stream/event-source.adapter';
import { FetchTransport } from '@/infrastructure/outbound/_shared/http-client/http-transport';
import { callApi } from '@/infrastructure/outbound/_shared/http-client/call-api';
import { createBrowserContainer } from '@/composition-root/browser/containers/browser-container';
import { traceTreeResponseSchema } from '@/contracts/api/v1/traces/traces.contract';
import { ErrAgentUnreachable, ErrSwitchOff } from '@/application/errors/shared';
import { isCausedBy } from '@/domain/base/app-error';
import { z } from 'zod';
import { TRACE_ID } from '../fakes/fake-agent';
import { inProcessFetch, ORIGIN, serverOf, type Server } from '../fakes/in-process';

/** BridgedEventSource is an EventSource that reads the stream route of the web server in process and dispatches what it reads. */
function bridgedEventSource(fetchFn: typeof fetch) {
  const opened: string[] = [];
  const create = (url: string): EventSourceLike => {
    opened.push(url);
    const listeners = new Map<string, (event: { data: string }) => void>();
    const source: EventSourceLike & { closed: boolean } = {
      onmessage: null,
      onerror: null,
      readyState: 1,
      closed: false,
      addEventListener: (type, listener) => void listeners.set(type, listener),
      close() {
        this.closed = true;
        (source as { readyState: number }).readyState = 2;
      },
    };
    void (async () => {
      const response = await fetchFn(url);
      if (response.status !== 200 || response.body === null) {
        (source as { readyState: number }).readyState = 2;
        source.onerror?.();
        return;
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      for (;;) {
        const { done, value } = await reader.read();
        if (done || source.closed) break;
        buffer += decoder.decode(value, { stream: true });
        let cut = buffer.indexOf('\n\n');
        while (cut >= 0) {
          const block = buffer.slice(0, cut);
          buffer = buffer.slice(cut + 2);
          const type = /^event: (.*)$/m.exec(block)?.[1] ?? 'message';
          const data = /^data: (.*)$/m.exec(block)?.[1] ?? '';
          if (type === 'message') source.onmessage?.({ data });
          else listeners.get(type)?.({ data });
          cut = buffer.indexOf('\n\n');
        }
      }
    })();
    return source;
  };
  return { create, opened };
}

function browserOf(server: Server) {
  const fetchFn = inProcessFetch(server);
  const events = bridgedEventSource(fetchFn);
  const controllers = createBrowserContainer({ env: { apiBaseUrl: ORIGIN }, fetch: fetchFn, eventSource: events.create as never });
  return { controllers, events, fetchFn };
}

async function settle(check: () => boolean): Promise<void> {
  for (let attempt = 0; attempt < 200 && !check(); attempt += 1) await new Promise((resolve) => setTimeout(resolve, 5));
}

describe('the browser clients against the real handlers in process', () => {
  it('runs the Testing screen end to end: a session, a message with a profile and a token, and its steps followed live', async () => {
    const server = serverOf();
    const { controllers } = browserOf(server);
    const screen = controllers.testing;
    await screen.start();
    expect(screen.getState()).toMatchObject({ sessionStatus: 'started', sessionId: 'session-1' });

    screen.setField('profile', 'dynamics-special_v1_0');
    screen.setField('token', 'profile-secret');
    screen.setField('message', 'hola');
    // The stream of the message is the recorded one; the fake service answers it whatever id the page chose.
    server.agent.streamBody = undefined;
    await screen.send();
    const state = screen.getState();
    expect(state.entries).toHaveLength(1);
    expect(state.entries[0]).toMatchObject({ success: true, response: 'The final answer.', httpStatus: 200 });
    expect(JSON.stringify(state.entries)).not.toContain('profile-secret');
    const sent = server.agent.seen.find((call) => call.path === '/session/message');
    expect(sent?.body).toMatchObject({ profile: 'dynamics-special_v1_0', token: 'profile-secret', client: 'web_ui' });
    expect((sent?.body as { request_id: string }).request_id).toBe(state.currentTraceId);

    await screen.end();
    expect(screen.getState().sessionStatus).toBe('none');
  });

  it('follows a message event by event through the stream route and ends with the complete tree', async () => {
    const server = serverOf();
    const { controllers, events } = browserOf(server);
    controllers.follower.follow(TRACE_ID);
    await settle(() => controllers.follower.getState().status === 'ended');
    const state = controllers.follower.getState();
    expect(events.opened[0]).toBe(`${ORIGIN}/api/v1/traces/${TRACE_ID}/stream?after=0`);
    expect(state.status).toBe('ended');
    expect(state.tree).toMatchObject({ status: 'completed', lastSeq: 36 });
    expect(state.tree?.steps.every((step) => step.status === 'ended')).toBe(true);

    const read = await controllers.traces.read.execute({ traceId: TRACE_ID });
    expect(read.ok && read.value.events).toHaveLength(36);
    expect(read.ok && read.value.tree).toEqual(JSON.parse(JSON.stringify(state.tree)));
  });

  it('reports a message the service does not keep as a stream that failed', async () => {
    const server = serverOf();
    const { controllers } = browserOf(server);
    controllers.follower.follow('3f2b8c1e-0000-4000-8000-0000000000ff');
    await settle(() => controllers.follower.getState().status === 'failed');
    expect(controllers.follower.getState()).toMatchObject({ status: 'failed', errorCode: 'StreamClosed' });
  });

  it('lists and forgets traces', async () => {
    const { controllers } = browserOf(serverOf());
    const list = await controllers.traces.list.execute({});
    expect(list.ok && list.value.traces[0].traceId).toBe(TRACE_ID);
    const one = await controllers.traces.forget.execute({ traceId: TRACE_ID });
    const all = await controllers.traces.forget.execute({});
    expect(one.ok && one.value.count).toBe(1);
    expect(all.ok).toBe(true);
  });

  it('shows the Dashboard: the switches, a table, and "unavailable" (not an error) when the switch is off', async () => {
    const on = browserOf(serverOf({ switches: { dashboard: true, traces: true, admin: false, docs: false } }));
    const switches = await on.controllers.dashboard.switches.execute();
    expect(switches.ok && switches.value.groups.filter((group) => group.on).map((group) => group.group)).toEqual(['dashboard', 'traces']);
    await on.controllers.dashboard.view.select('profiles', 'default-default');
    expect(on.controllers.dashboard.view.getState()).toMatchObject({ status: 'ready', view: 'profiles', entry: 'default-default' });

    const off = browserOf(serverOf({ switches: { dashboard: false, traces: true, admin: true, docs: true } }));
    await off.controllers.dashboard.view.select('usage');
    expect(off.controllers.dashboard.view.getState()).toMatchObject({ status: 'unavailable', content: undefined });

    const preview = await on.controllers.dashboard.preview.execute({ profile: 'default-default', step: 'draft_writer' });
    expect(preview.ok && preview.value.prompt.length).toBeGreaterThan(100);
  });

  it('keeps the cause across the wire, so a switch that is off is still found under the failure of the use case', async () => {
    const { controllers } = browserOf(serverOf({ switches: { dashboard: false, traces: true, admin: true, docs: true } }));
    const result = await controllers.dashboard.view.select('usage').then(() => controllers.dashboard.view.getState());
    expect(result.errorCode).toBe('SwitchOff');
    const read = await createBrowserContainer({ env: { apiBaseUrl: ORIGIN }, fetch: inProcessFetch(serverOf({ switches: { dashboard: false, traces: true, admin: true, docs: true } })) }).dashboard.view;
    await read.select('usage');
  });

  it('makes a tagged version from the form, and shows a name that exists and a switch that is off', async () => {
    const server = serverOf();
    const { controllers } = browserOf(server);
    const form = controllers.definitions.form;
    await form.open('default', 'profile', 'chat');
    expect(form.getState()).toMatchObject({ status: 'ready', tag: 'v1-0', dependents: ['profile/chat'] });
    await form.save();
    expect(form.getState()).toMatchObject({ status: 'saved', created: [{ pack: 'default', kind: 'profile', name: 'chat_v1_0', file: 'packs/default/profiles/chat_v1_0.json' }] });

    await form.save();
    expect(form.getState()).toMatchObject({ status: 'failed', errorCode: 'DefinitionExists' });
    expect(server.agent.created.size).toBe(1);

    const off = browserOf(serverOf({ switches: { dashboard: true, traces: true, admin: false, docs: true } }));
    await off.controllers.definitions.form.open('default', 'profile', 'chat');
    expect(off.controllers.definitions.form.getState().status).toBe('unavailable');
  });

  it('shows a chain that was refused and what it removed again', async () => {
    const server = serverOf();
    server.agent.dependents.set('flow/conversation', ['profile/chat']);
    server.agent.refuseCreate.add('profile/chat_v1_0');
    const { controllers } = browserOf(server);
    const form = controllers.definitions.form;
    await form.open('default', 'flow', 'conversation');
    form.setWithChain(true);
    await form.save();
    expect(form.getState()).toMatchObject({ status: 'failed', errorCode: 'AgentRejected', rolledBack: ['flow/conversation_v1-0'], problems: ['the definition is not valid', 'flow `x` does not exist'] });
    expect(server.agent.created.size).toBe(0);
  });

  it('removes a tagged version and refuses an original', async () => {
    const server = serverOf();
    const { controllers } = browserOf(server);
    const form = controllers.definitions.form;
    await form.open('default', 'profile', 'chat');
    await form.remove('default', 'profile', 'chat');
    expect(form.getState()).toMatchObject({ status: 'failed', errorCode: 'NotTagged' });
    await form.remove('default', 'profile', 'chat_v1_0');
    expect(form.getState().status).toBe('ready');
    expect(server.agent.removed).toEqual(['profile/chat_v1_0']);
  });

  it('never has the admin token: it is not in anything the browser got', async () => {
    const server = serverOf();
    const seen: string[] = [];
    const spy: typeof fetch = async (input, init) => {
      const response = await inProcessFetch(server)(input, init);
      seen.push(JSON.stringify([...response.headers.entries()]), await response.clone().text());
      return response;
    };
    const { controllers } = browserOf(server);
    void controllers;
    const container = createBrowserContainer({ env: { apiBaseUrl: ORIGIN }, fetch: spy });
    await container.dashboard.view.select('configuration');
    await container.traces.list.execute({});
    await container.dashboard.switches.execute();
    expect(seen.join('\n')).not.toContain('a-secret-admin-token');
  });
});

describe('the transport and the clients', () => {
  it('turns a network failure and an answer that is not in the contract into an unreachable service, and never retries', async () => {
    let calls = 0;
    const failing: typeof fetch = async () => {
      calls += 1;
      throw new TypeError('network down');
    };
    const down = await callApi(new FetchTransport('', failing), { method: 'POST', path: '/x', body: {}, success: z.object({ a: z.string() }) });
    expect(!down.ok && down.error.code).toBe(ErrAgentUnreachable.code);
    expect(calls).toBe(1);
    const odd: typeof fetch = async () => new Response('{"a":1}', { status: 200 });
    const wrong = await callApi(new FetchTransport('', odd), { method: 'GET', path: '/x', success: z.object({ a: z.string() }) });
    expect(!wrong.ok && wrong.error.code).toBe(ErrAgentUnreachable.code);
    const html: typeof fetch = async () => new Response('<html>', { status: 500 });
    const page = await callApi(new FetchTransport('', html), { method: 'GET', path: '/x', success: z.object({}) });
    expect(!page.ok && page.error.code).toBe(ErrAgentUnreachable.code);
  });

  it('rebuilds the error with its cause so isCausedBy still works', async () => {
    const body = JSON.stringify({ error: { code: 'ReadViewFailed', cause: 'SwitchOff' } });
    const reply: typeof fetch = async () => new Response(body, { status: 404 });
    const result = await callApi(new FetchTransport('', reply), { method: 'GET', path: '/x', success: z.object({}) });
    expect(!result.ok && isCausedBy(result.error, ErrSwitchOff)).toBe(true);
  });
});

describe('the event source adapter', () => {
  function fakeSource() {
    const handlers = new Map<string, (event: { data: string }) => void>();
    const source = {
      onmessage: null as ((event: { data: string }) => void) | null,
      onerror: null as (() => void) | null,
      readyState: 1,
      closed: false,
      addEventListener: (type: string, listener: (event: { data: string }) => void) => void handlers.set(type, listener),
      close() {
        this.closed = true;
      },
    };
    return { source, handlers };
  }

  const wire = { trace_id: TRACE_ID, seq: 1, t_ms: 5, type: 'step_started', step: 'a', attempt: 1, node: 'a/1', data: { reads: {} } };

  it('delivers events in the application shape, skips what is not an event, and ends once', () => {
    const { source, handlers } = fakeSource();
    const stream = new EventSourceTraceStream('', () => source);
    const seen: string[] = [];
    const close = stream.open(TRACE_ID, 3, {
      onEvent: (event) => seen.push(`event ${event.seq} ${event.tMs}`),
      onEnd: () => seen.push('end'),
      onLost: () => seen.push('lost'),
      onFailure: (code) => seen.push(`failure ${code}`),
    });
    source.onmessage?.({ data: JSON.stringify(wire) });
    source.onmessage?.({ data: '{not json' });
    source.onmessage?.({ data: JSON.stringify({ seq: 2 }) });
    handlers.get('end')?.({ data: '{}' });
    handlers.get('end')?.({ data: '{}' });
    source.readyState = 2;
    source.onerror?.();
    close();
    expect(seen).toEqual(['event 1 5', 'end']);
    expect(source.closed).toBe(true);
  });

  it('says the message was forgotten, and reports a stream that will not reconnect but not one that is retrying', () => {
    const lost = fakeSource();
    const seen: string[] = [];
    const listener = { onEvent: () => undefined, onEnd: () => seen.push('end'), onLost: () => seen.push('lost'), onFailure: (code: string) => seen.push(code) };
    new EventSourceTraceStream('', () => lost.source).open(TRACE_ID, 0, listener);
    lost.handlers.get('lost')?.({ data: '{}' });
    const retrying = fakeSource();
    new EventSourceTraceStream('', () => retrying.source).open(TRACE_ID, 0, listener);
    retrying.source.readyState = 0;
    retrying.source.onerror?.();
    retrying.source.readyState = 2;
    retrying.source.onerror?.();
    expect(seen).toEqual(['lost', 'StreamClosed']);
  });

  it('opens the stream of the page\'s own origin, from the sequence number it was given', () => {
    let url = '';
    const { source } = fakeSource();
    new EventSourceTraceStream('http://page.test', (made) => {
      url = made;
      return source;
    }).open('abc-1', 12, { onEvent: () => undefined, onEnd: () => undefined, onLost: () => undefined, onFailure: () => undefined });
    expect(url).toBe('http://page.test/api/v1/traces/abc-1/stream?after=12');
  });
});

describe('the contract of the tree', () => {
  it('is accepted by the browser client, a stray field is not', () => {
    const tree = { events: [], tree: { resumed: false, steps: [], status: 'running', ended: false, truncated: false, lastSeq: 0, request: null, response: null } };
    expect(traceTreeResponseSchema.safeParse(tree).success).toBe(true);
    expect(traceTreeResponseSchema.safeParse({ tree: { ...tree.tree, secret: 1 } }).success).toBe(false);
  });
});
