import '../../support/dom-environment';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import type { AppError } from '@/domain/base/app-error';
import { type Result, err, ok } from '@/domain/base/result';
import { ErrAgentUnreachable, ErrSwitchOff } from '@/application/errors/shared';
import { ErrSendMessageFailed } from '@/application/errors/testing';
import { ErrProfileNameInvalid } from '@/domain/testing/errors';
import { FollowTraceService } from '@/application/services/trace/follow-trace.service';
import { TestingScreenService } from '@/application/services/testing/testing-screen.service';
import type { ReadSwitchStatusPort, ReadViewPort, SwitchStatusOutboundDTO } from '@/application/public/dashboard';
import type { EndSessionPort, SendMessageInboundDTO, SendMessageOutboundDTO, SendMessagePort, StartSessionPort } from '@/application/public/testing';
import type { ForgetTracesPort, ListTracesPort, ReadTracePort, TraceEvent, TraceEventOutboundDTO } from '@/application/public/trace';
import { buildTraceTree } from '@/domain/trace/operations/build-trace-tree';
import { MASK } from '@/infrastructure/inbound/ui-react/testing/trace/mask-values';
import { TestingScreen } from '@/infrastructure/inbound/ui-react/testing/screens/testing-screen';
import { EventScript } from '../../fakes/trace-events';
import { FakeIds, FakeLogger, FakeTraceStream } from '../../fakes/ports';

afterEach(cleanup);

const FLOW = ['triage', 'project_manager', 'safety_gate', 'draft_writer'];

const wire = (event: TraceEvent): TraceEventOutboundDTO => ({ traceId: event.traceId, seq: event.seq, tMs: event.tMs, type: event.type, step: event.step, attempt: event.attempt, node: event.node, data: event.data });

function fullMessage(): EventScript {
  return new EventScript('msg-live')
    .accepted(FLOW)
    .stepStarted('triage', { user_message: 'my secret words' })
    .modelCall('triage', 1, 'model-a')
    .stepWrote('triage', { user_goal: 'greet' })
    .stepEnded('triage')
    .stepStarted('project_manager', { user_goal: 'greet' })
    .modelCall('project_manager', 1, 'model-b')
    .toolCall('project_manager', 1, 'customer_orders')
    .stepWrote('project_manager', { actions: [] })
    .stepEnded('project_manager')
    .stepStarted('safety_gate', { actions: [] })
    .stepEnded('safety_gate')
    .stepStarted('draft_writer', { user_goal: 'greet' })
    .modelCall('draft_writer', 1, 'model-b')
    .stepEnded('draft_writer')
    .ended();
}

class FakeSession implements StartSessionPort, SendMessagePort, EndSessionPort {
  readonly sent: SendMessageInboundDTO[] = [];
  gate: Promise<void> | undefined;
  reply: Partial<SendMessageOutboundDTO> = {};
  failSend: AppError | undefined;

  async execute(input: never): Promise<never> {
    return this.route(input);
  }

  private async route(input: Record<string, unknown>): Promise<never> {
    if ('username' in input) return ok({ sessionId: 'session-1', userId: String(input.userId), request: { user_id: input.userId }, httpStatus: 200, envelope: { data: { session_id: 'session-1' } }, elapsedMs: 10 }) as never;
    if ('message' in input) {
      const message = input as unknown as SendMessageInboundDTO;
      this.sent.push(message);
      if (this.gate !== undefined) await this.gate;
      if (this.failSend !== undefined) return err(this.failSend) as never;
      const { token: _token, ...shown } = { user_id: message.userId, session_id: message.sessionId, message: message.message, speak_movements: message.speakMovements, request_id: message.requestId, ...(message.profile ? { profile: message.profile } : {}), token: message.token };
      void _token;
      return ok({ traceId: message.requestId ?? 'x', request: shown, httpStatus: 200, envelope: { action: 'message_received', data: { response: 'hola' } }, elapsedMs: 4200, success: true, response: 'hola', awaitingUserInput: false, pauseId: undefined, ...this.reply }) as never;
    }
    return ok({ httpStatus: 200, envelope: {}, elapsedMs: 5 }) as never;
  }
}

const switchesOf = (traces: boolean): ReadSwitchStatusPort => ({
  execute: async (): Promise<Result<SwitchStatusOutboundDTO, AppError>> =>
    ok({ agentBaseUrl: 'http://x', healthy: true, groups: [{ group: 'dashboard', on: true }, { group: 'traces', on: traces }, { group: 'admin', on: false }, { group: 'docs', on: false }] }),
});

const profilesContent = [
  { name: 'default-chat', pack: 'default', enabled: true, needs_token: true, declaration: { name: 'chat', token_sha256: 'h1', token: 'tok-chat' } },
  { name: 'default-default', pack: 'default', enabled: true, needs_token: false, declaration: { name: 'default' } },
  { name: 'dynamics-special', pack: 'dynamics', enabled: true, needs_token: true, declaration: { name: 'special', token_sha256: 'h2', token: 'tok-special' } },
  { name: 'default-old', pack: 'default', enabled: false, needs_token: true, declaration: { token: 'tok-old' } },
  { name: 'robot-nameless_token', pack: 'robot', enabled: true, needs_token: false, declaration: {} },
];

/** profileView answers the Dashboard's profiles view the way the service does. */
const profileView = (listed: boolean): ReadViewPort => ({
  execute: async () => (listed ? ok({ view: 'profiles', content: profilesContent as never }) : err({ code: 'ReadViewFailed', cause: ErrSwitchOff })),
});

function world(options: { listed?: boolean; traces?: boolean; read?: ReadTracePort; list?: ListTracesPort; forget?: ForgetTracesPort; sessionFilter?: string } = {}) {
  const session = new FakeSession();
  const stream = new FakeTraceStream();
  const logger = new FakeLogger();
  const follower = new FollowTraceService(stream, logger);
  const testing = new TestingScreenService(session as unknown as StartSessionPort, session as unknown as SendMessagePort, session as unknown as EndSessionPort, follower, profileView(options.listed ?? true), new FakeIds(), logger);
  const noTraces = { execute: async () => err({ code: 'ReadTraceFailed', cause: ErrSwitchOff }) };
  render(
    <TestingScreen
      testing={testing}
      follower={follower}
      traces={{ list: options.list ?? (noTraces as unknown as ListTracesPort), read: options.read ?? (noTraces as unknown as ReadTracePort), forget: options.forget ?? (noTraces as unknown as ForgetTracesPort) }}
      switches={switchesOf(options.traces ?? true)}
      sessionFilter={options.sessionFilter}
    />,
  );
  return { session, stream, follower, testing };
}

async function startSession() {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Start session' }));
  });
  await screen.findByText('Session session-1');
}

async function type(label: string, value: string) {
  await act(async () => {
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  });
}

async function send(text: string) {
  await type('Message', text);
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));
  });
}

describe('the client', () => {
  it('warns that real models cost money, and treats every profile alike', async () => {
    const { session } = world({ listed: false });
    expect(screen.getByRole('note').textContent).toContain('Real models cost money');
    await startSession();
    await type('Profile', 'anything-at_all');
    await send('hola');
    expect(session.sent[0].profile).toBe('anything-at_all');
  });

  it('keeps the conversation in one session, and ends it', async () => {
    world();
    await startSession();
    expect((screen.getByRole('button', { name: 'Start session' }) as HTMLButtonElement).disabled).toBe(true);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'End session' }));
    });
    await waitFor(() => expect(screen.getByTestId('session-line').textContent).toBe('No session'));
  });

  it('shows the request as it was sent and the whole response envelope, with the total time', async () => {
    world();
    await startSession();
    await send('hola');
    const exchange = await screen.findByTestId('exchange-1');
    expect(within(exchange).getByTestId('exchange-1-time').textContent).toContain('4.20 s in total');
    expect(exchange.textContent).toContain('The service said');
    const pre = Array.from(exchange.querySelectorAll('pre')).map((node) => node.textContent ?? '');
    expect(pre[0]).toContain('"session_id": "session-1"');
    expect(pre[1]).toContain('"action": "message_received"');
  });

  it('types the profile token in a password field and shows it nowhere else', async () => {
    const { session } = world();
    await startSession();
    const token = screen.getByLabelText('Profile token') as HTMLInputElement;
    expect(token.type).toBe('password');
    await type('Profile token', 'profile-secret');
    await send('hola');
    expect(session.sent[0].token).toBe('profile-secret');
    const exchange = await screen.findByTestId('exchange-1');
    expect(exchange.textContent).not.toContain('profile-secret');
  });

  it('refuses inputs that are not a JSON object, and says to start a session first', async () => {
    const { session } = world();
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    });
    expect(screen.queryByRole('alert')).toBeNull();
    await startSession();
    await type('Inputs (a JSON object)', '[1]');
    await send('hola');
    expect((await screen.findByRole('alert')).textContent).toContain('The inputs are not a JSON object.');
    expect(session.sent).toHaveLength(0);
  });

  it('fills the pause_id when the service asks a question, and sends the answer with it', async () => {
    const { session } = world();
    await startSession();
    session.reply = { awaitingUserInput: true, pauseId: 'pause-9', response: '¿cuál?' };
    await send('pedido');
    expect(await screen.findByText('The service asked a question: answer it with the next message.')).toBeTruthy();
    expect((screen.getByLabelText('pause_id') as HTMLInputElement).value).toBe('pause-9');
    session.reply = {};
    await send('123');
    expect(session.sent[1].pauseId).toBe('pause-9');
  });

  it('closes the live stream opened for a message that was refused before it reached the service', async () => {
    const { session, stream, follower } = world();
    await startSession();
    session.failSend = ErrProfileNameInvalid;
    await send('hola');
    expect(stream.opened).toHaveLength(1);
    expect(stream.last.closed).toBe(true);
    expect(follower.getState().status).toBe('idle');
    expect(session.sent).toHaveLength(1);
  });

  it('keeps the stream open when the call itself failed after the message may have started', async () => {
    const { session, stream, follower } = world();
    await startSession();
    session.failSend = { code: ErrSendMessageFailed.code, cause: ErrAgentUnreachable };
    await send('hola');
    expect(stream.last.closed).toBe(false);
    expect(follower.getState().status).toBe('waiting');
  });

  it('offers the profiles by their public name in a dropdown, with no "no profile" choice, starts on default-default and fills in the token of the one chosen', async () => {
    const { session } = world();
    await startSession();
    const profile = (await screen.findByRole('combobox', { name: 'Profile' })) as HTMLSelectElement;
    await waitFor(() => expect(Array.from(profile.options).map((option) => option.value)).toEqual(['default-chat', 'default-default', 'dynamics-special', 'robot-nameless_token']));
    expect(profile.value).toBe('default-default');
    expect(screen.getByText(/A profile is compulsory/)).toBeTruthy();
    expect((screen.getByLabelText('Profile token') as HTMLInputElement).value).toBe('');
    await type('Profile', 'dynamics-special');
    expect((screen.getByLabelText('Profile token') as HTMLInputElement).value).toBe('tok-special');
    await type('Profile', 'default-chat');
    expect((screen.getByLabelText('Profile token') as HTMLInputElement).value).toBe('tok-chat');
    await send('hola');
    expect(session.sent[0]).toMatchObject({ profile: 'default-chat', token: 'tok-chat' });
    await type('Profile', 'default-default');
    expect((screen.getByLabelText('Profile token') as HTMLInputElement).value).toBe('');
  });

  it('starts on default-default even when the list of profiles cannot be read, in a text field', async () => {
    world({ listed: false });
    expect(((await screen.findByLabelText('Profile')) as HTMLInputElement).value).toBe('default-default');
  });

  it('falls back to a text field, with one line saying why, when the Dashboard switch is off', async () => {
    world({ listed: false });
    await startSession();
    expect(await screen.findByText(/The list of profiles needs the Dashboard/)).toBeTruthy();
    expect(screen.queryByRole('combobox', { name: 'Profile' })).toBeNull();
    expect((screen.getByLabelText('Profile') as HTMLInputElement).tagName).toBe('INPUT');
  });

  it('sends the last message again with a new request id', async () => {
    const { session } = world();
    await startSession();
    await send('hola');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send again' }));
    });
    expect(session.sent.map((item) => item.message)).toEqual(['hola', 'hola']);
    expect(session.sent[0].requestId).not.toBe(session.sent[1].requestId);
  });
});

describe('the tree of a message that is running', () => {
  async function running() {
    const w = world();
    await startSession();
    const gate = new Promise<void>((resolve) => {
      w.session.gate = Promise.resolve();
      void resolve;
    });
    void gate;
    let release: () => void = () => undefined;
    w.session.gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    await type('Message', 'hola');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Send' }));
    });
    const script = fullMessage();
    const feed = async (from: number, to: number) => {
      await act(async () => {
        for (const event of script.events.slice(from, to)) w.stream.last.listener.onEvent({ ...wire(event), traceId: w.stream.last.traceId });
      });
    };
    return { ...w, script, feed, release: async () => act(async () => release()) };
  }

  it('opens the stream before the message is sent and shows the steps still to run as pending', async () => {
    const w = await running();
    expect(w.stream.opened).toHaveLength(1);
    expect(w.session.sent[0].requestId).toBe(w.stream.last.traceId);
    expect(screen.getByTestId('running-message')).toBeTruthy();
    await w.feed(0, 1);
    const tree = await screen.findByTestId('trace-tree');
    expect(within(tree).getAllByTestId(/^node-/).map((node) => node.getAttribute('data-status'))).toEqual(['pending', 'pending', 'pending', 'pending']);
    await w.release();
  });

  it('marks the running step, keeps the finished ones final and grows event by event', async () => {
    const w = await running();
    const statuses = () => within(screen.getByTestId('trace-tree')).getAllByTestId(/^node-(triage|project_manager|safety_gate|draft_writer)$/).map((node) => node.getAttribute('data-status'));
    await w.feed(0, 2);
    expect(statuses()).toEqual(['running', 'pending', 'pending', 'pending']);
    expect(screen.getByTestId('trace-status').textContent).toBe('running');
    await w.feed(2, 8);
    expect(statuses()).toEqual(['ended', 'running', 'pending', 'pending']);
    await w.feed(8, w.script.events.length);
    expect(statuses()).toEqual(['ended', 'ended', 'ended', 'ended']);
    expect(screen.getByTestId('trace-status').textContent).toBe('completed');
    await w.release();
    expect(await screen.findByTestId('exchange-1')).toBeTruthy();
  });

  it('shows the input, the state diff, the model calls with tokens and cost, and the tool call of a step', async () => {
    const w = await running();
    await w.feed(0, w.script.events.length);
    const manager = screen.getByTestId('node-project_manager');
    expect(manager.textContent).toContain('120 tokens');
    expect(manager.textContent).toContain('$0.002000');
    expect(within(manager).getByTestId('node-project_manager/1/model/1').textContent).toContain('model model-b');
    expect(within(manager).getByTestId('node-project_manager/1/tool/1').textContent).toContain('tool customer_orders');
    expect(manager.textContent).toContain('reads: user_goal');
    expect(manager.textContent).toContain('wrote: actions');
    expect(manager.textContent).toContain('Input and tool scope');
    expect(manager.textContent).toContain('State diff');
    await w.release();
  });

  it('expands every node, collapses every node, and opens by hand', async () => {
    const w = await running();
    await w.feed(0, w.script.events.length);
    const open = () => Array.from(screen.getByTestId('trace-tree').querySelectorAll('details[data-testid^="node-"]')).filter((node) => node.hasAttribute('open')).length;
    fireEvent.click(screen.getByRole('button', { name: 'Collapse all' }));
    expect(open()).toBe(0);
    fireEvent.click(screen.getByRole('button', { name: 'Expand all' }));
    expect(open()).toBe(screen.getByTestId('trace-tree').querySelectorAll('details[data-testid^="node-"]').length);
    await w.release();
  });

  it('copies a node as JSON', async () => {
    const w = await running();
    await w.feed(0, w.script.events.length);
    const written: string[] = [];
    Object.defineProperty(window.navigator, 'clipboard', { configurable: true, value: { writeText: async (text: string) => void written.push(text) } });
    const triage = screen.getByTestId('node-triage');
    await act(async () => {
      fireEvent.click(within(triage).getAllByRole('button', { name: 'Copy as JSON' }).pop() as HTMLElement);
    });
    const copied = JSON.parse(written[0]);
    expect(copied.node).toMatchObject({ name: 'triage', status: 'ended' });
    expect(copied.events.length).toBeGreaterThan(0);
    await w.release();
  });

  it('hides values in the display only, and shows them again', async () => {
    const w = await running();
    await w.feed(0, w.script.events.length);
    const detail = () => screen.getByTestId('node-triage').textContent ?? '';
    const open = () => fireEvent.click(screen.getByRole('button', { name: 'Expand all' }));
    open();
    const block = screen.getByTestId('node-triage');
    for (const summary of Array.from(block.querySelectorAll('details details summary'))) fireEvent.click(summary);
    for (const details of Array.from(block.querySelectorAll('details'))) details.setAttribute('open', '');
    expect(detail()).toContain('my secret words');
    fireEvent.click(screen.getByLabelText('Hide values'));
    expect(detail()).not.toContain('my secret words');
    expect(detail()).toContain(MASK);
    expect(w.session.sent[0].message).toBe('hola');
    fireEvent.click(screen.getByLabelText('Hide values'));
    expect(detail()).toContain('my secret words');
    await w.release();
  });
});

describe('a message that stopped', () => {
  it('highlights the node where the flow stopped, shows why, and marks the rest as not run; jump opens it', async () => {
    const w = world();
    await startSession();
    await send('hola');
    const script = new EventScript('x')
      .accepted(FLOW)
      .stepStarted('triage')
      .stepEnded('triage')
      .stepStarted('project_manager')
      .add('step_ended', 'project_manager/1', 'project_manager', 1, { status: 'failed', failure_kind: 'RATE_LIMIT', duration_ms: 12 })
      .stopped('failure', 'a step failed', 'project_manager')
      .skipped('safety_gate', 'an earlier step failed')
      .skipped('draft_writer', 'an earlier step failed')
      .ended();
    await act(async () => {
      for (const event of script.events) w.stream.last.listener.onEvent({ ...wire(event), traceId: w.stream.last.traceId });
    });
    const tree = screen.getByTestId('trace-tree');
    expect(tree.getAttribute('data-status')).toBe('failed');
    expect(tree.textContent).toContain('stopped at project_manager: failure (a step failed)');
    const manager = screen.getByTestId('node-project_manager');
    expect(manager.className).toContain('border-destructive');
    expect(manager.hasAttribute('open')).toBe(true);
    expect(screen.getByTestId('node-safety_gate').getAttribute('data-status')).toBe('skipped');
    expect(screen.getByTestId('node-safety_gate').textContent).toContain('not run');
    const scrolled = vi.fn();
    (manager as HTMLElement).scrollIntoView = scrolled;
    fireEvent.click(screen.getByRole('button', { name: 'Collapse all' }));
    expect(manager.hasAttribute('open')).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: 'Jump to the running or stopped node' }));
    expect(manager.hasAttribute('open')).toBe(true);
    expect(scrolled).toHaveBeenCalled();
  });
});

describe('the trace routes', () => {
  it('works as a plain client and says the live view is unavailable when they are off', async () => {
    const w = world({ traces: false });
    expect(await screen.findByText(/unavailable: switch AI_AGENT_INTERNAL_TRACES is off/)).toBeTruthy();
    await startSession();
    await send('hola');
    const exchange = await screen.findByTestId('exchange-1');
    expect(exchange.textContent).toContain('hola');
    expect(within(exchange).queryByRole('button', { name: 'Show the steps' })).toBeNull();
    expect(screen.queryByTestId('trace-tree')).toBeNull();
    expect(w.session.sent).toHaveLength(1);
  });

  it('opens an older message of the session as the same tree, on demand', async () => {
    const events = fullMessage().events;
    const read: ReadTracePort = { execute: async () => ok({ tree: buildTraceTree(events), events }) };
    world({ read });
    await startSession();
    await send('first');
    await send('second');
    const first = await screen.findByTestId('exchange-1');
    await act(async () => {
      fireEvent.click(within(first).getByRole('button', { name: 'Show the steps' }));
    });
    const tree = await within(first).findByTestId('trace-tree');
    expect(tree.getAttribute('data-status')).toBe('completed');
    expect(within(tree).getAllByTestId(/^node-(triage|project_manager|safety_gate|draft_writer)$/)).toHaveLength(4);
  });

  it('says a switch that is off when an older message cannot be read', async () => {
    world();
    await startSession();
    await send('first');
    const first = await screen.findByTestId('exchange-1');
    await act(async () => {
      fireEvent.click(within(first).getByRole('button', { name: 'Show the steps' }));
    });
    expect(await within(first).findByRole('status')).toBeTruthy();
    expect(first.textContent).toContain('unavailable: switch AI_AGENT_INTERNAL_TRACES is off');
  });

  it('lists the kept messages of a session from the Dashboard link, opens one and forgets one', async () => {
    const events = fullMessage().events;
    const list: ListTracesPort = { execute: async (input) => ok({ traces: [{ traceId: 'trace-aaaa-1111', sessionId: String(input.sessionId), profile: 'special', startedAt: 't0', status: 'ended', events: 36 }] }) };
    const read: ReadTracePort = { execute: async () => ok({ tree: buildTraceTree(events), events }) };
    const forgotten: (string | undefined)[] = [];
    const forget: ForgetTracesPort = { execute: async (input) => (forgotten.push(input.traceId), ok({ count: 1 })) };
    world({ list, read, forget, sessionFilter: 'session-7' });
    const panel = await screen.findByTestId('session-traces');
    expect(within(panel).getByText('Kept messages of session session-7')).toBeTruthy();
    expect(await within(panel).findByText('trace-aaaa-1111')).toBeTruthy();
    await act(async () => {
      fireEvent.click(within(panel).getByRole('button', { name: /Open the steps/ }));
    });
    expect(await within(panel).findByTestId('trace-tree')).toBeTruthy();
    await act(async () => {
      fireEvent.click(within(panel).getAllByRole('button', { name: 'Forget' })[0]);
    });
    expect(forgotten).toEqual(['trace-aaaa-1111']);
    expect(await within(panel).findByText('The service keeps no message of this session.')).toBeTruthy();
    cleanup();
  });
});

describe('the Testing screens hold no logic of the core or the network', () => {
  const root = resolve(__dirname, '..', '..', '..', 'src', 'infrastructure', 'inbound', 'ui-react', 'testing');
  const filesOf = (dir: string): string[] => readdirSync(dir).flatMap((name) => (statSync(join(dir, name)).isDirectory() ? filesOf(join(dir, name)) : [join(dir, name)]));

  it('has no fetch, no router call, no environment variable and no stream of its own', () => {
    const files = filesOf(root);
    expect(files.length).toBeGreaterThan(8);
    for (const file of files) {
      expect(readFileSync(file, 'utf8'), file).not.toMatch(/\bfetch\(|useRouter|usePathname|useSearchParams|router\.(push|replace)|process\.env|EventSource|localStorage|sessionStorage|document\.cookie/);
    }
  });
});
