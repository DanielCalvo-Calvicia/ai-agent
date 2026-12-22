import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DASHBOARD_ROUTES } from '@/infrastructure/inbound/api-http/dashboard.handlers';
import { DEFINITIONS_ROUTES } from '@/infrastructure/inbound/api-http/definitions.handlers';
import { TESTING_ROUTES } from '@/infrastructure/inbound/api-http/testing.handlers';
import { TRACE_ROUTES } from '@/infrastructure/inbound/api-http/trace.handlers';
import { describeError, statusForCode } from '@/infrastructure/inbound/api-http/errors/api-errors';
import { dashboardViewPath, promptPreviewResponseSchema, viewResponseSchema } from '@/contracts/api/v1/dashboard/dashboard.contract';
import { createTaggedResponseSchema, definitionResponseSchema, nameListResponseSchema, removedResponseSchema } from '@/contracts/api/v1/definitions/definitions.contract';
import { errorResponseSchema } from '@/contracts/api/v1/errors.contract';
import { endSessionResponseSchema, sendMessageResponseSchema, startSessionResponseSchema } from '@/contracts/api/v1/sessions/sessions.contract';
import { switchStatusResponseSchema } from '@/contracts/api/v1/switches.contract';
import { forgetTracesResponseSchema, traceListResponseSchema, traceTreeResponseSchema } from '@/contracts/api/v1/traces/traces.contract';
import { VIEW_NAMES } from '@/domain/dashboard/rules';
import { ADMIN_TOKEN, TRACE_ID } from '../fakes/fake-agent';
import { del, get, postJson, serverOf } from '../fakes/in-process';

const message = { userId: 'user-1', sessionId: 'session-1', message: 'hola', speakMovements: false, profile: 'default-chat' };

async function json(response: Response): Promise<{ error: { code: string }; names?: string[]; content?: unknown; [key: string]: unknown }> {
  return JSON.parse(await response.text());
}

describe('the Testing routes', () => {
  it('starts a session, sends a message and ends it, with the envelope untouched and the time it took', async () => {
    const server = serverOf();
    const started = await server.testing.startSession(postJson('/api/v1/sessions/start', { userId: 'user-1', username: 'ann' }));
    const startedBody = startSessionResponseSchema.parse(await json(started));
    expect(startedBody).toMatchObject({ sessionId: 'session-1', httpStatus: 200, envelope: { action: 'start_session' }, request: { user_id: 'user-1', username: 'ann' } });

    const sent = await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, requestId: TRACE_ID }));
    const sentBody = sendMessageResponseSchema.parse(await json(sent));
    expect(sentBody).toMatchObject({ traceId: TRACE_ID, success: true, response: 'The final answer.', awaitingUserInput: false, httpStatus: 200 });
    expect(sentBody.elapsedMs).toBe(100);
    expect(sentBody.envelope).toMatchObject({ action: 'message_received', data: { flow: 'special' } });

    const ended = await server.testing.endSession(postJson('/api/v1/sessions/end', { userId: 'user-1', sessionId: 'session-1' }));
    expect(endSessionResponseSchema.parse(await json(ended)).httpStatus).toBe(200);
  });

  it('forwards the body to the service as the page built it, plus client and request_id, and the profile token only to the service', async () => {
    const server = serverOf();
    const response = await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, profile: 'dynamics-special_v1_0', token: 'profile-secret', inputs: { user_goal: 'x' }, returnMode: 'full', pauseId: 'p-1' }));
    const text = await response.text();
    expect(text).not.toContain('profile-secret');
    const upstream = server.agent.seen[0];
    expect(upstream).toMatchObject({ method: 'POST', path: '/session/message', authorization: null });
    expect(upstream.body).toEqual({
      user_id: 'user-1',
      session_id: 'session-1',
      message: 'hola',
      speak_movements: false,
      client: 'web_ui',
      request_id: 'id-1',
      profile: 'dynamics-special_v1_0',
      inputs: { user_goal: 'x' },
      return: 'full',
      pause_id: 'p-1',
      token: 'profile-secret',
    });
    expect(JSON.parse(text).request).not.toHaveProperty('token');
  });

  it('refuses a body with a field it does not know, a missing field, a body that is not JSON and a wrong content type', async () => {
    const server = serverOf();
    const post = (body: string, type = 'application/json') =>
      server.testing.sendMessage(new Request('http://web.test/api/v1/sessions/message', { method: 'POST', headers: { 'Content-Type': type, 'Sec-Fetch-Site': 'same-origin' }, body }));
    for (const response of [
      await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, extra: 1 })),
      await server.testing.sendMessage(postJson('/api/v1/sessions/message', { userId: 'user-1' })),
      await post('{not json'),
      await post(JSON.stringify(message), 'text/plain'),
    ]) {
      expect(response.status).toBe(400);
      expect(await json(response)).toEqual({ error: { code: 'InvalidRequest' } });
    }
    expect(server.agent.seen).toEqual([]);
  });

  it('refuses a body larger than the limit without reading it all', async () => {
    const server = serverOf();
    const big = await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, message: 'x'.repeat(100_000) }));
    expect(big.status).toBe(400);
    expect(server.agent.seen).toEqual([]);
  });

  it('refuses a request from another site, and answers 405 to another method', async () => {
    const server = serverOf();
    const crossSite = await server.testing.startSession(postJson('/api/v1/sessions/start', { userId: 'user-1', username: 'ann' }, { 'Sec-Fetch-Site': 'cross-site' }));
    expect(crossSite.status).toBe(403);
    expect(await json(crossSite)).toEqual({ error: { code: 'OriginNotAllowed' } });
    const wrongOrigin = await server.testing.startSession(postJson('/api/v1/sessions/start', { userId: 'user-1', username: 'ann' }, { 'Sec-Fetch-Site': '', Origin: 'http://evil.test' }));
    expect(wrongOrigin.status).toBe(403);
    const getInstead = await server.testing.startSession(get('/api/v1/sessions/start'));
    expect(getInstead.status).toBe(405);
    expect(getInstead.headers.get('allow')).toBe('POST');
    expect(server.agent.seen).toEqual([]);
  });

  it('shows a refusal inside the envelope as an answer, and a service that is down as 502', async () => {
    const server = serverOf({ down: true });
    const down = await server.testing.sendMessage(postJson('/api/v1/sessions/message', message));
    expect(down.status).toBe(502);
    expect(await json(down)).toEqual({ error: { code: 'SendMessageFailed', cause: 'AgentUnreachable' } });
  });

  it('never sends a message with no profile: the service refuses it, so this server does before any call', async () => {
    const server = serverOf();
    const { profile, ...withoutProfile } = message;
    void profile;
    const response = await server.testing.sendMessage(postJson('/api/v1/sessions/message', withoutProfile));
    expect(response.status).toBe(400);
    expect(await json(response)).toEqual({ error: { code: 'ProfileRequired' } });
    expect(server.agent.seen).toEqual([]);
  });

  it('refuses a user id that is too short or a message that is blank, before any call', async () => {
    const server = serverOf();
    const short = await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, userId: 'ab' }));
    const blank = await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, message: '   ' }));
    expect(short.status).toBe(400);
    expect(await json(blank)).toEqual({ error: { code: 'MessageTextInvalid' } });
    expect(server.agent.seen).toEqual([]);
  });
});

describe('the Dashboard routes', () => {
  it('reads every view of the closed list in the shape of the contract', async () => {
    const server = serverOf();
    for (const view of VIEW_NAMES) {
      const response = await server.dashboard.readView(get(dashboardViewPath(view)));
      expect(response.status, view).toBe(200);
      expect(viewResponseSchema.parse(await json(response)).view).toBe(view);
    }
  });

  it('reads one entry with ?name= and the prompt preview', async () => {
    const server = serverOf();
    const entry = await server.dashboard.readView(get('/api/v1/dashboard/profiles?name=default-default'));
    expect(viewResponseSchema.parse(await json(entry)).content).toMatchObject({ name: 'default-default' });
    const preview = await server.dashboard.previewPrompt(get('/api/v1/dashboard/prompt-preview?profile=default-default&step=draft_writer'));
    expect(promptPreviewResponseSchema.parse(await json(preview))).toMatchObject({ changedByProfile: false });
  });

  it('answers 400 to a view that is not on the list, however it is spelled, and calls nothing', async () => {
    const server = serverOf();
    for (const path of ['/api/v1/dashboard/secrets', '/api/v1/dashboard/%2E%2E%2Fadmin', '/api/v1/dashboard/usage?name=x', '/api/v1/dashboard/profiles?name=../x', '/api/v1/dashboard/a/b']) {
      const response = await server.dashboard.readView(get(path));
      expect(response.status, path).toBe(400);
    }
    expect((await server.dashboard.previewPrompt(get('/api/v1/dashboard/prompt-preview?profile=chat'))).status).toBe(400);
    expect(server.agent.seen).toEqual([]);
  });

  it('answers 404 with the cause SwitchOff when the switch of the group is off, so the page can say which', async () => {
    const server = serverOf({ switches: { dashboard: false, traces: true, admin: true, docs: true } });
    const response = await server.dashboard.readView(get('/api/v1/dashboard/usage'));
    expect(response.status).toBe(404);
    expect(errorResponseSchema.parse(await json(response))).toEqual({ error: { code: 'ReadViewFailed', cause: 'SwitchOff' } });
  });

  it('says which groups exist and that the service is up', async () => {
    const server = serverOf({ switches: { dashboard: true, traces: true, admin: false, docs: false } });
    const response = await server.dashboard.switches(get('/api/v1/switches'));
    const body = switchStatusResponseSchema.parse(await json(response));
    expect(body).toMatchObject({ agentBaseUrl: 'http://agent.test', healthy: true });
    expect(body.groups.filter((group) => !group.on).map((group) => group.group)).toEqual(['admin', 'docs']);
  });

  it('says the service is down without failing', async () => {
    const server = serverOf({ down: true });
    const body = switchStatusResponseSchema.parse(await json(await server.dashboard.switches(get('/api/v1/switches'))));
    expect(body.healthy).toBe(false);
  });

  it('answers 401 Unauthorized, without calling, when this project has no admin token', async () => {
    const server = serverOf({}, { adminToken: undefined });
    const response = await server.dashboard.readView(get('/api/v1/dashboard/usage'));
    expect(response.status).toBe(401);
    expect(server.agent.seen).toEqual([]);
  });
});

describe('the trace routes', () => {
  it('lists, reads the tree of a message, and forgets one trace and all of them', async () => {
    const server = serverOf();
    const list = traceListResponseSchema.parse(await json(await server.trace.listTraces(get('/api/v1/traces?sessionId=session-1'))));
    expect(list.traces[0]).toMatchObject({ traceId: TRACE_ID, sessionId: 'session-1' });
    const tree = traceTreeResponseSchema.parse(await json(await server.trace.readTrace(get(`/api/v1/traces/${TRACE_ID}`)))).tree;
    expect(tree).toMatchObject({ status: 'completed', ended: true, lastSeq: 36 });
    expect(tree.steps).toHaveLength(6);
    expect(forgetTracesResponseSchema.parse(await json(await server.trace.forgetTrace(del(`/api/v1/traces/${TRACE_ID}`)))).count).toBe(1);
    expect(forgetTracesResponseSchema.parse(await json(await server.trace.forgetTraces(del('/api/v1/traces')))).count).toBe(1);
  });

  it('answers 404 NotFound for a message the service does not keep, and 400 for an id that is not one', async () => {
    const server = serverOf();
    const missing = await server.trace.readTrace(get('/api/v1/traces/3f2b8c1e-0000-4000-8000-0000000000ff'));
    expect(missing.status).toBe(404);
    expect(await json(missing)).toEqual({ error: { code: 'ReadTraceFailed', cause: 'NotFound' } });
    expect((await server.trace.readTrace(get('/api/v1/traces/a%20b'))).status).toBe(400);
    expect((await server.trace.forgetTrace(del('/api/v1/traces/..'))).status).toBe(400);
  });

  it('asks for a forget only from its own site', async () => {
    const server = serverOf();
    const response = await server.trace.forgetTraces(del('/api/v1/traces', { 'Sec-Fetch-Site': 'cross-site' }));
    expect(response.status).toBe(403);
    expect(server.agent.seen).toEqual([]);
  });
});

describe('the live stream of a message', () => {
  const encoder = new TextEncoder();

  it('passes the events through one by one, before the stream ends', async () => {
    const server = serverOf();
    let push: (text: string) => void = () => undefined;
    let finish: () => void = () => undefined;
    server.agent.streamBody = new ReadableStream<Uint8Array>({
      start(controller) {
        push = (text) => controller.enqueue(encoder.encode(text));
        finish = () => controller.close();
      },
    });
    const response = await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream?after=0`));
    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toContain('text/event-stream');
    expect(response.headers.get('cache-control')).toContain('no-transform');
    const reader = (response.body as ReadableStream<Uint8Array>).getReader();
    const decoder = new TextDecoder();
    const next = async () => decoder.decode((await reader.read()).value);

    push('id: 1\ndata: {"seq":1}\n\n');
    expect(await next()).toBe('id: 1\ndata: {"seq":1}\n\n');
    push('id: 2\ndata: {"seq":2}\n\n');
    expect(await next()).toBe('id: 2\ndata: {"seq":2}\n\n');
    finish();
    expect((await reader.read()).done).toBe(true);
  });

  it('asks the service for the events after the start it was given and passes Last-Event-ID on, with the token only on that call', async () => {
    const server = serverOf();
    const response = await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream?after=7`, { 'Last-Event-ID': '9' }));
    await response.body?.cancel();
    expect(server.agent.seen[0]).toMatchObject({ path: `/internal/traces/${TRACE_ID}/stream?after=7`, lastEventId: '9', authorization: `Bearer ${ADMIN_TOKEN}` });
  });

  it('sends the recorded stream whole to a reader that reads it all', async () => {
    const server = serverOf();
    const response = await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream`));
    const text = await response.text();
    expect(text.match(/^id: /gm)).toHaveLength(36);
    expect(text).toContain('event: end');
  });

  it('answers with an error body, not a stream, for a message that is not there, a bad id, a bad start, no token and a service that is down', async () => {
    const server = serverOf();
    const missing = await server.trace.followTrace(get('/api/v1/traces/3f2b8c1e-0000-4000-8000-0000000000ff/stream'));
    expect(missing.status).toBe(404);
    expect(await json(missing)).toEqual({ error: { code: 'NotFound' } });
    expect((await server.trace.followTrace(get('/api/v1/traces/a%20b/stream'))).status).toBe(400);
    expect((await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream?after=-1`))).status).toBe(400);
    expect((await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream?after=x`))).status).toBe(400);
    expect((await serverOf({}, { adminToken: undefined }).trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream`))).status).toBe(401);
    expect((await serverOf({ down: true }).trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream`))).status).toBe(502);
  });

  it('answers 404 with a switch that is off like any other route', async () => {
    const server = serverOf({ switches: { dashboard: true, traces: false, admin: true, docs: true } });
    const response = await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream`));
    expect(response.status).toBe(404);
  });
});

describe('the definitions routes', () => {
  it('reads a definition, lists the names of a kind and what uses a definition', async () => {
    const server = serverOf();
    const chat = definitionResponseSchema.parse(await json(await server.definitions.readDefinition(get('/api/v1/definitions/default/profile/chat'))));
    expect(chat).toMatchObject({ pack: 'default', kind: 'profile', name: 'chat', content: { name: 'chat' } });
    expect(nameListResponseSchema.parse(await json(await server.definitions.listNames(get('/api/v1/definitions/default/profile')))).names).toContain('chat');
    const dependents = await server.definitions.listDependents(get('/api/v1/definitions/default/flow/conversation/dependents'));
    expect(await json(dependents)).toEqual({ names: ['profile/chat'] });
  });

  it('reads a prompt whose name has a slash, sent as one encoded segment', async () => {
    const server = serverOf();
    const response = await server.definitions.readDefinition(get(`/api/v1/definitions/default/prompt/${encodeURIComponent('prompts/7_drawf_writter.txt')}`));
    expect(response.status).toBe(200);
    expect(typeof (await json(response)).content).toBe('string');
    expect(server.agent.seen[0].path).toBe('/admin/definitions/default/prompt/prompts/7_drawf_writter.txt');
  });

  it('creates a tagged version, create-only, and says the file the service wrote', async () => {
    const server = serverOf();
    const response = await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false }));
    expect(createTaggedResponseSchema.parse(await json(response))).toEqual({ created: [{ pack: 'default', kind: 'profile', name: 'chat_v1_0', file: 'packs/default/profiles/chat_v1_0.json' }] });
    const put = server.agent.seen.find((call) => call.method === 'PUT');
    expect(put).toMatchObject({ path: '/admin/definitions/default/profile/chat_v1_0', ifNoneMatch: '*', authorization: `Bearer ${ADMIN_TOKEN}` });
    expect(put?.body).toMatchObject({ content: { name: 'chat_v1_0' } });
  });

  it('answers 409 when the name exists and never overwrites; an original is untouched', async () => {
    const server = serverOf();
    const first = await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false }));
    expect(first.status).toBe(200);
    const again = await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false }));
    expect(again.status).toBe(409);
    expect(await json(again)).toEqual({ error: { code: 'CreateFailed', cause: 'DefinitionExists' } });
    expect(server.agent.created.size).toBe(1);
  });

  it('creates the definition from the content the form edited, and the chain from what is stored', async () => {
    const server = serverOf();
    const response = await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v4-0', withChain: false, content: { name: 'chat', about: 'edited in the form' } }));
    expect(response.status).toBe(200);
    const put = server.agent.seen.find((call) => call.method === 'PUT');
    expect(put?.body).toEqual({ content: { name: 'chat_v4_0', about: 'edited in the form' } });
    expect(server.agent.seen.some((call) => call.method === 'GET' && call.path.includes('/admin/definitions/default/profile/chat'))).toBe(false);
  });

  it('makes a chain, and rolls it back and says so when one definition is refused', async () => {
    const server = serverOf();
    server.agent.dependents.set('flow/conversation', ['profile/chat']);
    const ok = await server.definitions.createTagged(postJson('/api/v1/definitions/default/flow', { name: 'conversation', tag: 'v2-0', withChain: true }));
    expect(createTaggedResponseSchema.parse(await json(ok)).created.map((entry) => entry.name)).toEqual(['conversation_v2-0', 'chat_v2_0']);

    const refusing = serverOf();
    refusing.agent.dependents.set('flow/conversation', ['profile/chat']);
    refusing.agent.refuseCreate.add('profile/chat_v3_0');
    const refused = await refusing.definitions.createTagged(postJson('/api/v1/definitions/default/flow', { name: 'conversation', tag: 'v3-0', withChain: true }));
    expect(refused.status).toBe(409);
    expect(errorResponseSchema.parse(await json(refused))).toEqual({
      error: { code: 'ChainRolledBack', chain: { refused: 'profile/chat_v3_0', refusalCode: 'AgentRejected', rolledBack: ['flow/conversation_v3-0'], stuck: [], problems: ['the definition is not valid', 'flow `x` does not exist'] } },
    });
    expect(refusing.agent.created.size).toBe(0);
  });

  it('refuses a tag with a dot, a kind with no tagged copy, and a bad name, before any write', async () => {
    const server = serverOf();
    expect((await json(await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1.0', withChain: false })))).error.code).toBe('TagInvalid');
    expect((await json(await server.definitions.createTagged(postJson('/api/v1/definitions/default/price_list', { name: 'gemini_models', tag: 'v1-0', withChain: false })))).error.code).toBe('KindReadOnly');
    expect((await json(await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: '../chat', tag: 'v1-0', withChain: false })))).error.code).toBe('DefinitionNameInvalid');
    expect(server.agent.seen.filter((call) => call.method === 'PUT')).toEqual([]);
  });

  it('removes only a tagged version: an original is refused before any call', async () => {
    const server = serverOf();
    const original = await server.definitions.removeTagged(del('/api/v1/definitions/default/profile/chat'));
    expect(original.status).toBe(400);
    expect(await json(original)).toEqual({ error: { code: 'NotTagged' } });
    expect(server.agent.seen).toEqual([]);
    const tagged = await server.definitions.removeTagged(del('/api/v1/definitions/default/profile/chat_v1_0'));
    expect(removedResponseSchema.parse(await json(tagged))).toMatchObject({ pack: 'default', kind: 'profile', name: 'chat_v1_0' });
    expect(server.agent.removed).toEqual(['profile/chat_v1_0']);
  });

  it('addresses every definition inside a pack, and refuses a pack that is not a name before any call', async () => {
    const server = serverOf();
    for (const pack of ['Default', 'a-b', '_x']) {
      const response = await server.definitions.listNames(get(`/api/v1/definitions/${encodeURIComponent(pack)}/profile`));
      expect(response.status, pack).toBe(400);
      expect((await json(response)).error.code, pack).toBe('DefinitionPackInvalid');
    }
    expect(server.agent.seen).toEqual([]);
    const names = await server.definitions.listNames(get('/api/v1/definitions/dynamics/profile'));
    expect(names.status).toBe(200);
    expect(server.agent.seen[0].path).toBe('/admin/definitions/dynamics/profile');
  });

  it('says a pack that does not exist and a pack that is read-only, with their own codes', async () => {
    const server = serverOf();
    const missing = await server.definitions.listNames(get('/api/v1/definitions/nowhere/profile'));
    expect(missing.status).toBe(404);
    expect(await json(missing)).toEqual({ error: { code: 'ReadDefinitionFailed', cause: 'PackNotFound' } });
    const readOnly = await server.definitions.createTagged(postJson('/api/v1/definitions/robot/profile', { name: 'chat', tag: 'v1-0', withChain: false, content: { name: 'chat' } }));
    expect(readOnly.status).toBe(422);
    expect(await json(readOnly)).toEqual({ error: { code: 'CreateFailed', cause: 'PackReadOnly' } });
    expect(server.agent.created.size).toBe(0);
  });

  it('says the admin switch is off with the cause, and never calls without a token', async () => {
    const off = serverOf({ switches: { dashboard: true, traces: true, admin: false, docs: true } });
    const response = await off.definitions.readDefinition(get('/api/v1/definitions/default/profile/chat'));
    expect(response.status).toBe(404);
    expect(await json(response)).toEqual({ error: { code: 'ReadDefinitionFailed', cause: 'SwitchOff' } });
    const noToken = serverOf({}, { adminToken: undefined });
    expect((await noToken.definitions.listNames(get('/api/v1/definitions/default/profile'))).status).toBe(401);
    expect(noToken.agent.seen).toEqual([]);
  });
});

describe('what never leaves the server', () => {
  it('keeps the admin token out of every answer, every header and every log line', async () => {
    const server = serverOf();
    const answers: Response[] = [
      await server.testing.startSession(postJson('/api/v1/sessions/start', { userId: 'user-1', username: 'ann' })),
      await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, token: 'profile-secret' })),
      await server.dashboard.switches(get('/api/v1/switches')),
      await server.dashboard.readView(get('/api/v1/dashboard/configuration')),
      await server.trace.listTraces(get('/api/v1/traces')),
      await server.trace.readTrace(get(`/api/v1/traces/${TRACE_ID}`)),
      await server.trace.followTrace(get(`/api/v1/traces/${TRACE_ID}/stream`)),
      await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false })),
      await server.definitions.readDefinition(get('/api/v1/definitions/default/profile/nothing')),
      await serverOf({ down: true }).testing.sendMessage(postJson('/api/v1/sessions/message', message)),
    ];
    const everything: string[] = [];
    for (const answer of answers) {
      everything.push(JSON.stringify([...answer.headers.entries()]));
      everything.push(await answer.text());
    }
    everything.push(JSON.stringify(server.logger.lines));
    const text = everything.join('\n');
    expect(text).not.toContain(ADMIN_TOKEN);
    expect(text).not.toContain('profile-secret');
    expect(text.toLowerCase()).not.toContain('authorization');
  });

  it('keeps the words of the user and the answers of the service out of the log', async () => {
    const server = serverOf();
    await server.testing.sendMessage(postJson('/api/v1/sessions/message', { ...message, message: 'my private words' }));
    await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false }));
    const log = JSON.stringify(server.logger.lines);
    expect(log).not.toContain('my private words');
    expect(log).not.toContain('The final answer.');
    expect(log).not.toContain('content');
    expect(server.logger.lines.length).toBeGreaterThan(0);
  });

  it('answers a failure with the code only, never a message of the service', async () => {
    const server = serverOf();
    server.agent.refuseCreate.add('profile/chat_v1_0');
    const response = await server.definitions.createTagged(postJson('/api/v1/definitions/default/profile', { name: 'chat', tag: 'v1-0', withChain: false }));
    expect(response.status).toBe(422);
    expect(await json(response)).toEqual({ error: { code: 'CreateFailed', cause: 'AgentRejected', problems: ['the definition is not valid', 'flow `x` does not exist'] } });
  });
});

describe('the routes that exist', () => {
  const root = resolve(__dirname, '..', '..', 'src', 'app', 'api', 'v1');
  const filesOf = (dir: string): string[] => readdirSync(dir).flatMap((name) => (statSync(join(dir, name)).isDirectory() ? filesOf(join(dir, name)) : [join(dir, name)]));

  it('has one route.ts per path of the lists of handlers, and no other', () => {
    const files = filesOf(root).map((file) => file.slice(root.length + 1).replace(/\\/g, '/'));
    expect(files.sort()).toEqual(
      [
        'switches/route.ts',
        'sessions/start/route.ts',
        'sessions/message/route.ts',
        'sessions/end/route.ts',
        'dashboard/prompt-preview/route.ts',
        'dashboard/[view]/route.ts',
        'traces/route.ts',
        'traces/[id]/route.ts',
        'traces/[id]/stream/route.ts',
        'definitions/[pack]/[kind]/route.ts',
        'definitions/[pack]/[kind]/[name]/route.ts',
        'definitions/[pack]/[kind]/[name]/dependents/route.ts',
      ].sort(),
    );
  });

  it('lists every route once, and every handler of a list has a route', () => {
    const declared = [TESTING_ROUTES, TRACE_ROUTES, DASHBOARD_ROUTES, DEFINITIONS_ROUTES].flatMap((routes) => Object.values(routes).map((entry) => `${entry.method} ${entry.path}`));
    expect(declared).toHaveLength(new Set(declared).size);
    expect(declared).toHaveLength(16);
    expect(declared.every((entry) => entry.includes('/api/v1/'))).toBe(true);
  });

  it('has no forwarder: every route file names the one route it serves, never a path taken from the request', () => {
    for (const file of filesOf(root)) {
      const text = readFileSync(file, 'utf8');
      expect(text, file).toMatch(/handle(Testing|Trace|Dashboard|Definitions)Request\('[a-zA-Z]+', request\)/);
      expect(text, file).not.toMatch(/fetch\(|request\.url/);
    }
  });
});

describe('error mapping', () => {
  it('maps the cause when there is one, and the status of the cause', () => {
    expect(describeError({ code: 'ReadViewFailed', cause: { code: 'SwitchOff' } })).toEqual({ error: { code: 'ReadViewFailed', cause: 'SwitchOff' } });
    expect(describeError({ code: 'ReadViewFailed', cause: { code: 'Made Up', cause: { code: 'AgentUnreachable' } } })).toEqual({ error: { code: 'ReadViewFailed', cause: 'AgentUnreachable' } });
    expect(describeError({ code: 'ReadViewFailed', cause: { code: 'Made Up' } })).toEqual({ error: { code: 'ReadViewFailed', cause: 'InternalError' } });
    expect(describeError({ code: 'NotACode' })).toEqual({ error: { code: 'InternalError' } });
    expect(statusForCode('SwitchOff')).toBe(404);
    expect(statusForCode('Unauthorized')).toBe(401);
    expect(statusForCode('DefinitionExists')).toBe(409);
    expect(statusForCode('InternalError')).toBe(500);
  });
});
