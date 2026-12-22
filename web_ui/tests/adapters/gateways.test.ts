import { describe, expect, it } from 'vitest';
import { FetchAgentTransport } from '@/infrastructure/outbound/_shared/agent-http/agent-transport';
import { errorOfStatus } from '@/infrastructure/outbound/_shared/agent-http/call-agent';
import { FetchDashboardGateway } from '@/infrastructure/outbound/dashboard/dashboard-gateway/fetch.adapter';
import { FetchDefinitionsGateway } from '@/infrastructure/outbound/definitions/definitions-gateway/fetch.adapter';
import { FetchAgentPublicGateway } from '@/infrastructure/outbound/testing/agent-public-gateway/fetch.adapter';
import { FetchTraceGateway } from '@/infrastructure/outbound/trace/trace-gateway/fetch.adapter';
import { AgentTraceRelay } from '@/infrastructure/outbound/trace/trace-stream/agent-relay.adapter';
import { ErrAgentAnswerInvalid, ErrAgentRejected, ErrAgentUnreachable, ErrDefinitionExists, ErrNotFound, ErrPackNotFound, ErrPackReadOnly, ErrSwitchOff, ErrUnauthorized } from '@/application/errors/shared';
import { ADMIN_TOKEN, FakeAgent, TRACE_ID } from '../fakes/fake-agent';

function wired(options: ConstructorParameters<typeof FakeAgent>[0] = {}) {
  const agent = new FakeAgent(options);
  const transport = new FetchAgentTransport('http://agent.test', agent.fetch);
  const bearer = () => ADMIN_TOKEN;
  return { agent, transport, bearer };
}

describe('the public gateway', () => {
  it('sends the body it is given to the three public routes, with no token, and returns the envelope untouched with the status', async () => {
    const { agent, transport } = wired();
    const gateway = new FetchAgentPublicGateway(transport);
    const started = await gateway.startSession({ user_id: 'user-1', username: 'ann' });
    const sent = await gateway.sendMessage({ user_id: 'user-1', session_id: 'session-1', message: 'hola', token: 'profile-token' });
    const ended = await gateway.endSession({ user_id: 'user-1', session_id: 'session-1' });
    expect(started.ok && started.value).toMatchObject({ httpStatus: 200, envelope: { action: 'start_session', data: { session_id: 'session-1' } } });
    expect(sent.ok && sent.value.envelope).toMatchObject({ action: 'message_received', data: { response: 'The final answer.' } });
    expect(ended.ok).toBe(true);
    expect(agent.seen.map((call) => `${call.method} ${call.path}`)).toEqual(['POST /session/start', 'POST /session/message', 'POST /session/end']);
    expect(agent.seen.every((call) => call.authorization === null)).toBe(true);
    expect(agent.seen[1].body).toEqual({ user_id: 'user-1', session_id: 'session-1', message: 'hola', token: 'profile-token' });
  });

  it('says the service is unreachable when it is down, and keeps the cause out of the code', async () => {
    const { transport } = wired({ down: true });
    const result = await new FetchAgentPublicGateway(transport).sendMessage({ message: 'x' });
    expect(!result.ok && result.error.code).toBe(ErrAgentUnreachable.code);
  });

  it('returns a refusal of the service (a 422 of its validation) as an answer, and refuses a body that is not JSON', async () => {
    const refusing = (body: string, status: number) => new FetchAgentTransport('http://agent.test', async () => new Response(body, { status }));
    const refused = await new FetchAgentPublicGateway(refusing('{"detail":[{"msg":"bad"}]}', 422)).sendMessage({});
    expect(refused.ok && refused.value).toMatchObject({ httpStatus: 422, envelope: { detail: [{ msg: 'bad' }] } });
    const html = await new FetchAgentPublicGateway(refusing('<html>', 502)).sendMessage({});
    expect(!html.ok && html.error).toBe(ErrAgentAnswerInvalid);
  });
});

describe('the trace gateway', () => {
  it('lists the messages, reads the events after a sequence number and forgets one, with the admin token', async () => {
    const { agent, transport, bearer } = wired();
    const gateway = new FetchTraceGateway(transport, bearer);
    const list = await gateway.listTraces('session-1');
    expect(list.ok && list.value.traces[0]).toMatchObject({ traceId: TRACE_ID, sessionId: 'session-1', profile: 'default-default', status: 'ended' });
    const all = await gateway.readTrace(TRACE_ID, 0);
    const later = await gateway.readTrace(TRACE_ID, 30);
    expect(all.ok && all.value).toMatchObject({ ended: true, lastSeq: 36 });
    expect(all.ok && all.value.events[0]).toMatchObject({ traceId: TRACE_ID, seq: 1, type: 'message_accepted', node: 'message' });
    expect(later.ok && later.value.events.map((event) => event.seq)).toEqual([31, 32, 33, 34, 35, 36]);
    const forgotten = await gateway.forgetTraces(TRACE_ID);
    expect(forgotten.ok && forgotten.value.count).toBe(1);
    expect(agent.seen.map((call) => `${call.method} ${call.path}`)).toEqual([
      'GET /internal/traces?session_id=session-1',
      `GET /internal/traces/${TRACE_ID}?after=0`,
      `GET /internal/traces/${TRACE_ID}?after=30`,
      `DELETE /internal/traces/${TRACE_ID}`,
    ]);
    expect(agent.seen.every((call) => call.authorization === `Bearer ${ADMIN_TOKEN}`)).toBe(true);
  });

  it('does not call the service without a token, and says Unauthorized', async () => {
    const { agent, transport } = wired();
    const gateway = new FetchTraceGateway(transport, () => undefined);
    const result = await gateway.listTraces(undefined);
    expect(!result.ok && result.error).toBe(ErrUnauthorized);
    expect(agent.seen).toEqual([]);
  });

  it('tells a switch that is off from a message that is not there, and a wrong token from both', async () => {
    const off = wired({ switches: { dashboard: true, traces: false, admin: true, docs: true } });
    const switchOff = await new FetchTraceGateway(off.transport, off.bearer).listTraces(undefined);
    expect(!switchOff.ok && switchOff.error).toBe(ErrSwitchOff);
    const on = wired();
    const unknown = await new FetchTraceGateway(on.transport, on.bearer).readTrace('3f2b8c1e-0000-4000-8000-0000000000ff', 0);
    expect(!unknown.ok && unknown.error).toBe(ErrNotFound);
    const wrong = await new FetchTraceGateway(on.transport, () => 'wrong').listTraces(undefined);
    expect(!wrong.ok && wrong.error).toBe(ErrUnauthorized);
  });

  it('refuses an answer in a shape the contract does not know', async () => {
    const odd = new FetchAgentTransport('http://agent.test', async () => new Response('{"data":{"traces":"none"}}', { status: 200 }));
    const result = await new FetchTraceGateway(odd, () => 'token').listTraces(undefined);
    expect(!result.ok && result.error.code).toBe(ErrAgentAnswerInvalid.code);
  });
});

describe('the trace relay', () => {
  it('opens the stream with the token and passes Last-Event-ID and the start on', async () => {
    const { agent, transport, bearer } = wired();
    const relay = new AgentTraceRelay(transport, bearer);
    const opened = await relay.open({ traceId: TRACE_ID, afterSeq: 5, lastEventId: '9', signal: new AbortController().signal });
    expect(opened.status).toBe(200);
    expect(opened.body).not.toBeNull();
    expect(agent.seen[0]).toMatchObject({ path: `/internal/traces/${TRACE_ID}/stream?after=5`, authorization: `Bearer ${ADMIN_TOKEN}`, lastEventId: '9' });
  });

  it('says 401 without a token and 502 when the service is down, and calls nothing in the first case', async () => {
    const { agent, transport } = wired();
    expect((await new AgentTraceRelay(transport, () => undefined).open({ traceId: TRACE_ID, afterSeq: 0, lastEventId: undefined, signal: new AbortController().signal })).status).toBe(401);
    expect(agent.seen).toEqual([]);
    const down = wired({ down: true });
    expect((await new AgentTraceRelay(down.transport, down.bearer).open({ traceId: TRACE_ID, afterSeq: 0, lastEventId: undefined, signal: new AbortController().signal })).status).toBe(502);
  });
});

describe('the dashboard gateway', () => {
  const gatewayOf = (w: ReturnType<typeof wired>) => new FetchDashboardGateway('http://agent.test', w.transport, w.bearer);

  it('reads a view, one entry and the prompt preview', async () => {
    const w = wired();
    const gateway = gatewayOf(w);
    const usage = await gateway.readView('usage', undefined);
    const entry = await gateway.readView('profiles', 'default-default');
    const preview = await gateway.previewPrompt('default-default', 'draft_writer');
    expect(usage.ok && usage.value.view).toBe('usage');
    expect(entry.ok && entry.value.content).toMatchObject({ name: 'default-default', pack: 'default', local_name: 'default' });
    expect(preview.ok && preview.value).toMatchObject({ promptFile: 'prompts/7_drawf_writter.txt', changedByProfile: false });
    expect(w.agent.seen.map((call) => call.path)).toEqual(['/internal/dashboard/usage', '/internal/dashboard/profiles/default-default', '/internal/dashboard/prompts/preview?profile=default-default&step=draft_writer']);
  });

  it('finds out which groups exist by asking each one: a 404 means off, anything else means on', async () => {
    const all = await gatewayOf(wired()).readSwitches();
    expect(all.ok && all.value).toMatchObject({ agentBaseUrl: 'http://agent.test', healthy: true });
    expect(all.ok && all.value.groups.map((group) => [group.group, group.on])).toEqual([['dashboard', true], ['traces', true], ['admin', true], ['docs', true]]);
    const some = await gatewayOf(wired({ switches: { dashboard: true, traces: true, admin: false, docs: false } })).readSwitches();
    expect(some.ok && some.value.groups.filter((group) => !group.on).map((group) => group.group)).toEqual(['admin', 'docs']);
  });

  it('still says a group is on when the token is wrong or missing (the route exists)', async () => {
    const w = wired();
    const noToken = await new FetchDashboardGateway('http://agent.test', w.transport, () => undefined).readSwitches();
    expect(noToken.ok && noToken.value.groups.every((group) => group.on)).toBe(true);
  });

  it('is not healthy, and shows every group off, when the service is down, without failing', async () => {
    const down = await gatewayOf(wired({ down: true })).readSwitches();
    expect(down.ok && down.value).toMatchObject({ healthy: false });
    expect(down.ok && down.value.groups.every((group) => !group.on)).toBe(true);
  });

  it('does not call a view without a token', async () => {
    const w = wired();
    const result = await new FetchDashboardGateway('http://agent.test', w.transport, () => undefined).readView('usage', undefined);
    expect(!result.ok && result.error).toBe(ErrUnauthorized);
    expect(w.agent.seen).toEqual([]);
  });
});

describe('the definitions gateway', () => {
  const gatewayOf = (w: ReturnType<typeof wired>) => new FetchDefinitionsGateway(w.transport, w.bearer);

  it('reads a definition, lists the names of a kind and what uses a definition, always inside a pack', async () => {
    const w = wired();
    const gateway = gatewayOf(w);
    const chat = await gateway.readDefinition('default', 'profile', 'chat');
    const names = await gateway.listNames('default', 'profile');
    const dependents = await gateway.listDependents('default', 'flow', 'conversation');
    expect(chat.ok && chat.value).toMatchObject({ pack: 'default', kind: 'profile', name: 'chat', content: { name: 'chat' } });
    expect(names.ok && names.value.names).toContain('chat');
    expect(dependents.ok && dependents.value.names).toEqual(['profile/chat']);
    expect(w.agent.seen.map((call) => call.path)).toEqual([
      '/admin/definitions/default/profile/chat',
      '/admin/definitions/default/profile',
      '/admin/definitions/default/flow/conversation/dependents',
    ]);
  });

  it('reads a prompt by its path, each segment encoded and the slash kept', async () => {
    const w = wired();
    const prompt = await gatewayOf(w).readDefinition('default', 'prompt', 'prompts/7_drawf_writter.txt');
    expect(prompt.ok && typeof prompt.value.content).toBe('string');
    expect(w.agent.seen[0].path).toBe('/admin/definitions/default/prompt/prompts/7_drawf_writter.txt');
  });

  it('asks the prices of the providers at their own address, with no pack', async () => {
    const w = wired();
    await gatewayOf(w).readDefinition('default', 'price_list', 'gemini_models');
    await gatewayOf(w).listNames('default', 'price_list');
    expect(w.agent.seen.map((call) => call.path)).toEqual(['/admin/prices/gemini_models', '/admin/prices']);
  });

  it('always creates with If-None-Match: * so a name that exists is refused by the service and nothing is written', async () => {
    const w = wired();
    const gateway = gatewayOf(w);
    const created = await gateway.createDefinition('default', 'profile', 'chat_v1_0', { name: 'chat_v1_0' });
    expect(created.ok && created.value).toMatchObject({ pack: 'default', kind: 'profile', name: 'chat_v1_0', version: 2 });
    const again = await gateway.createDefinition('default', 'profile', 'chat_v1_0', { name: 'chat_v1_0', about: 'other' });
    expect(!again.ok && again.error).toBe(ErrDefinitionExists);
    const original = await gateway.createDefinition('default', 'profile', 'chat', { name: 'chat' });
    expect(!original.ok && original.error).toBe(ErrDefinitionExists);
    const puts = w.agent.seen.filter((call) => call.method === 'PUT');
    expect(puts).toHaveLength(3);
    expect(puts.every((call) => call.ifNoneMatch === '*')).toBe(true);
    expect(puts[0].path).toBe('/admin/definitions/default/profile/chat_v1_0');
    expect(w.agent.created.get('profile/chat_v1_0')).toEqual({ name: 'chat_v1_0' });
  });

  it('removes a definition and says a refusal of the service as a rejection', async () => {
    const w = wired();
    const removed = await gatewayOf(w).removeDefinition('default', 'profile', 'chat_v1_0');
    expect(removed.ok && removed.value).toMatchObject({ pack: 'default', kind: 'profile', name: 'chat_v1_0' });
    w.agent.refuseCreate.add('profile/x_v1_0');
    const refused = await gatewayOf(w).createDefinition('default', 'profile', 'x_v1_0', {});
    expect(!refused.ok && refused.error).toEqual({ ...ErrAgentRejected, problems: ['the definition is not valid', 'flow `x` does not exist'] });
  });

  it('tells a pack that does not exist, and a pack installed as a package that cannot be written, from any other refusal', async () => {
    const w = wired();
    const gateway = gatewayOf(w);
    const missing = await gateway.listNames('nowhere', 'profile');
    expect(!missing.ok && missing.error).toBe(ErrPackNotFound);
    const readable = await gateway.readDefinition('robot', 'profile', 'chat');
    expect(readable.ok).toBe(true);
    const created = await gateway.createDefinition('robot', 'profile', 'chat_v1_0', {});
    expect(!created.ok && created.error).toBe(ErrPackReadOnly);
    const removed = await gateway.removeDefinition('robot', 'profile', 'chat_v1_0');
    expect(!removed.ok && removed.error).toBe(ErrPackReadOnly);
  });

  it('does not call the service without a token, and tells a switch that is off', async () => {
    const w = wired();
    expect((await new FetchDefinitionsGateway(w.transport, () => undefined).listNames('default', 'profile')).ok).toBe(false);
    expect(w.agent.seen).toEqual([]);
    const off = wired({ switches: { dashboard: true, traces: true, admin: false, docs: true } });
    const result = await gatewayOf(off).listNames('default', 'profile');
    expect(!result.ok && result.error).toBe(ErrSwitchOff);
  });
});

describe('errorOfStatus', () => {
  it('turns a status into an error of the application and never keeps what the service wrote', () => {
    expect(errorOfStatus(404, { detail: 'Not Found' })).toBe(ErrSwitchOff);
    expect(errorOfStatus(404, { status: 'error' })).toBe(ErrNotFound);
    expect(errorOfStatus(401, undefined)).toBe(ErrUnauthorized);
    expect(errorOfStatus(403, undefined)).toBe(ErrUnauthorized);
    expect(errorOfStatus(409, undefined)).toBe(ErrDefinitionExists);
    expect(errorOfStatus(422, { detail: 'secret words' })).toBe(ErrAgentRejected);
    expect(errorOfStatus(503, undefined)).toBe(ErrAgentUnreachable);
  });
});
