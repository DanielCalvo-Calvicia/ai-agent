import { describe, expect, it } from 'vitest';
import { ErrAgentUnreachable, ErrSwitchOff } from '@/application/errors/shared';
import { ErrEndSessionFailed, ErrInputsInvalid, ErrNoSession, ErrProfileRequired, ErrSendMessageFailed, ErrStartSessionFailed, ErrUserIdInvalid, ErrUsernameRequired } from '@/application/errors/testing';
import { EndSessionService } from '@/application/services/testing/end-session.service';
import { SendMessageService } from '@/application/services/testing/send-message.service';
import { StartSessionService } from '@/application/services/testing/start-session.service';
import { TestingScreenService } from '@/application/services/testing/testing-screen.service';
import { FollowTraceService } from '@/application/services/trace/follow-trace.service';
import { ErrMessageTextInvalid, ErrProfileNameInvalid } from '@/domain/testing/errors';
import type { ReadViewPort } from '@/application/public/dashboard';
import { ok, err } from '@/domain/base/result';
import { FakeClock, FakeIds, FakeLogger, FakePublicGateway, FakeTraceStream } from '../../fakes/ports';

const profilesContent = [
  { name: 'default-chat', pack: 'default', local_name: 'chat', enabled: true, needs_token: true, declaration: { name: 'chat', token_sha256: 'h1', token: 'tok-chat' } },
  { name: 'default-default', pack: 'default', local_name: 'default', enabled: true, needs_token: false, declaration: { name: 'default' } },
  { name: 'dynamics-special', pack: 'dynamics', local_name: 'special', enabled: true, needs_token: true, declaration: { name: 'special', token_sha256: 'h2', token: 'tok-special' } },
  { name: 'default-old', pack: 'default', local_name: 'old', enabled: false, needs_token: true, declaration: { token: 'tok-old' } },
  { name: 'robot-nameless_token', pack: 'robot', local_name: 'nameless_token', enabled: true, needs_token: false, declaration: {} },
];

/** profileView answers the Dashboard's profiles view the way the service does. */
const profileView = (): ReadViewPort => ({ execute: async () => ok({ view: 'profiles', content: profilesContent as never }) });

function world() {
  const gateway = new FakePublicGateway();
  const logger = new FakeLogger();
  const ids = new FakeIds();
  const stream = new FakeTraceStream();
  const send = new SendMessageService(gateway, new FakeClock(250), ids, logger);
  const start = new StartSessionService(gateway, new FakeClock(), logger);
  const end = new EndSessionService(gateway, new FakeClock(), logger);
  const follower = new FollowTraceService(stream, logger);
  const screen = new TestingScreenService(start, send, end, follower, profileView(), ids, logger);
  return { gateway, logger, ids, stream, send, start, end, follower, screen };
}

const base = { userId: 'user-1', sessionId: 'sess-1', message: 'hola', speakMovements: true, profile: 'default-chat' };

describe('StartSession', () => {
  it('sends only what the page gave and returns the session id and the envelope untouched', async () => {
    const { start, gateway } = world();
    const result = await start.execute({ userId: 'user-1', username: 'daniel', email: ' ', sessionName: 'one' });
    expect(gateway.started[0]).toEqual({ user_id: 'user-1', username: 'daniel', session_name: 'one' });
    expect(result.ok && result.value).toMatchObject({ sessionId: 'sess-1', httpStatus: 200, elapsedMs: 250 });
  });

  it('refuses a short user id and a blank user name before any call', async () => {
    const { start, gateway } = world();
    const shortId = await start.execute({ userId: 'ab', username: 'x' });
    const blank = await start.execute({ userId: 'user-1', username: '  ' });
    expect(!shortId.ok && shortId.error).toBe(ErrUserIdInvalid);
    expect(!blank.ok && blank.error).toBe(ErrUsernameRequired);
    expect(gateway.started).toEqual([]);
  });

  it('wraps a transport failure and keeps its cause', async () => {
    const { start, gateway } = world();
    gateway.failWith = ErrAgentUnreachable;
    const result = await start.execute({ userId: 'user-1', username: 'x' });
    expect(!result.ok && result.error).toEqual({ code: ErrStartSessionFailed.code, cause: ErrAgentUnreachable });
  });
});

describe('SendMessage', () => {
  it('adds only client and request_id, and keeps the token out of the request it returns', async () => {
    const { send, gateway } = world();
    const result = await send.execute({ ...base, profile: 'dynamics-special', token: 'secret-token', inputs: { user_goal: 'x' }, returnMode: 'full', pauseId: 'p-1' });
    const body = gateway.sent[0];
    expect(body).toEqual({
      user_id: 'user-1',
      session_id: 'sess-1',
      message: 'hola',
      speak_movements: true,
      client: 'web_ui',
      request_id: 'id-1',
      profile: 'dynamics-special',
      inputs: { user_goal: 'x' },
      return: 'full',
      pause_id: 'p-1',
      token: 'secret-token',
    });
    expect(result.ok).toBe(true);
    if (!result.ok) return;
    expect(result.value.request).not.toHaveProperty('token');
    expect(JSON.stringify(result.value)).not.toContain('secret-token');
    expect(result.value).toMatchObject({ traceId: 'id-1', httpStatus: 200, success: true, response: 'hola', awaitingUserInput: false, elapsedMs: 250 });
  });

  it('does not send blank optional fields and uses the request id it was given', async () => {
    const { send, gateway, ids } = world();
    await send.execute({ ...base, token: '', pauseId: '', requestId: 'mine-1' });
    expect(gateway.sent[0]).toEqual({ user_id: 'user-1', session_id: 'sess-1', message: 'hola', speak_movements: true, client: 'web_ui', request_id: 'mine-1', profile: 'default-chat' });
    expect(ids.newId()).toBe('id-1');
  });

  it('never sends a message with no profile: the service refuses it (PROFILE_REQUIRED), so the page does before any call', async () => {
    const { send, gateway } = world();
    const none = await send.execute({ ...base, profile: undefined });
    const blank = await send.execute({ ...base, profile: '  ' });
    expect(!none.ok && none.error).toBe(ErrProfileRequired);
    expect(!blank.ok && blank.error).toBe(ErrProfileRequired);
    expect(gateway.sent).toEqual([]);
  });

  it('sends the message exactly as typed', async () => {
    const { send, gateway } = world();
    await send.execute({ ...base, message: '  ¿cómo va el pedido 123?  ' });
    expect(gateway.sent[0].message).toBe('  ¿cómo va el pedido 123?  ');
  });

  it('reads a question that waits for an answer, with its pause id', async () => {
    const { send, gateway } = world();
    gateway.messageData = { success: true, response: '¿cuál?', awaiting_user_input: true, pause_id: 'pause-9' };
    const result = await send.execute(base);
    expect(result.ok && result.value).toMatchObject({ awaitingUserInput: true, pauseId: 'pause-9', response: '¿cuál?' });
  });

  it('reports a refusal inside the envelope as an answer, not as a failure', async () => {
    const { send, gateway } = world();
    gateway.messageData = { success: false, response: 'lo siento', error_code: 'INVALID_PROFILE' };
    const result = await send.execute({ ...base, profile: 'nope-nope' });
    expect(result.ok && result.value).toMatchObject({ success: false, response: 'lo siento' });
  });

  it('refuses what the domain refuses before any call', async () => {
    const { send, gateway } = world();
    const blank = await send.execute({ ...base, message: '  ' });
    const profile = await send.execute({ ...base, profile: 'Bad Profile' });
    const userId = await send.execute({ ...base, userId: 'x' });
    expect(!blank.ok && blank.error).toBe(ErrMessageTextInvalid);
    expect(!profile.ok && profile.error).toBe(ErrProfileNameInvalid);
    expect(!userId.ok && userId.error).toBe(ErrUserIdInvalid);
    expect(gateway.sent).toEqual([]);
  });

  it('accepts a public profile name, `<pack>-<profile>`, tagged or not', async () => {
    const { send, gateway } = world();
    await send.execute({ ...base, profile: 'dynamics-special_v1_0' });
    expect(gateway.sent[0].profile).toBe('dynamics-special_v1_0');
  });

  it('logs no token, no body and no words of the user', async () => {
    const { send, logger, gateway } = world();
    await send.execute({ ...base, token: 'secret-token', message: 'my secret words' });
    gateway.failWith = ErrAgentUnreachable;
    await send.execute({ ...base, token: 'secret-token', message: 'my secret words' });
    const text = JSON.stringify(logger.lines);
    expect(text).not.toContain('secret-token');
    expect(text).not.toContain('my secret words');
    expect(logger.lines.length).toBeGreaterThan(0);
  });

  it('wraps a transport failure', async () => {
    const { send, gateway } = world();
    gateway.failWith = ErrAgentUnreachable;
    const result = await send.execute(base);
    expect(!result.ok && result.error.code).toBe(ErrSendMessageFailed.code);
  });
});

describe('EndSession', () => {
  it('ends the session and wraps a failure', async () => {
    const { end, gateway } = world();
    const ended = await end.execute({ userId: 'user-1', sessionId: 'sess-1' });
    expect(gateway.ended[0]).toEqual({ user_id: 'user-1', session_id: 'sess-1' });
    expect(ended.ok).toBe(true);
    gateway.failWith = ErrAgentUnreachable;
    const failed = await end.execute({ userId: 'user-1', sessionId: 'sess-1' });
    expect(!failed.ok && failed.error.code).toBe(ErrEndSessionFailed.code);
  });
});

describe('TestingScreenService', () => {
  it('goes none, starting, started, and sends a message with the stream opened first', async () => {
    const { screen, stream, gateway } = world();
    const seen: string[] = [];
    screen.subscribe(() => seen.push(screen.getState().sessionStatus));
    await screen.start();
    expect(screen.getState()).toMatchObject({ sessionStatus: 'started', sessionId: 'sess-1' });
    expect(seen).toEqual(['starting', 'started']);

    screen.setField('message', 'hola');
    screen.setField('profile', 'dynamics-special');
    screen.setField('token', 'tok');
    await screen.send();
    expect(stream.opened).toHaveLength(1);
    expect(stream.last.traceId).toBe(gateway.sent[0].request_id);
    const state = screen.getState();
    expect(state.entries).toHaveLength(1);
    expect(state).toMatchObject({ sending: false, currentTraceId: gateway.sent[0].request_id, form: { message: '' } });
    expect(JSON.stringify(state.entries)).not.toContain('tok"');
    expect(gateway.sent[0]).toMatchObject({ profile: 'dynamics-special', token: 'tok' });
  });

  it('shows sending while the message is in flight', async () => {
    const { screen, gateway } = world();
    await screen.start();
    let release: () => void = () => undefined;
    gateway.gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    screen.setField('message', 'hola');
    const pending = screen.send();
    expect(screen.getState().sending).toBe(true);
    release();
    await pending;
    expect(screen.getState().sending).toBe(false);
  });

  it('does not send a second message while one is in flight', async () => {
    const { screen, gateway } = world();
    await screen.start();
    let release: () => void = () => undefined;
    gateway.gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    screen.setField('message', 'hola');
    const first = screen.send();
    await screen.send();
    release();
    await first;
    expect(gateway.sent).toHaveLength(1);
  });

  it('carries the pause id of a question into the next message, and clears it after the answer', async () => {
    const { screen, gateway } = world();
    await screen.start();
    gateway.messageData = { success: true, response: '¿cuál?', awaiting_user_input: true, pause_id: 'pause-9' };
    screen.setField('message', 'pedido');
    await screen.send();
    expect(screen.getState()).toMatchObject({ awaitingUserInput: true, form: { pauseId: 'pause-9' } });
    gateway.messageData = { success: true, response: 'ok', awaiting_user_input: false };
    screen.setField('message', '123');
    await screen.send();
    expect(gateway.sent[1].pause_id).toBe('pause-9');
    expect(screen.getState()).toMatchObject({ awaitingUserInput: false, form: { pauseId: '' } });
  });

  it('sends the last message again', async () => {
    const { screen, gateway } = world();
    await screen.start();
    screen.setField('message', 'hola');
    await screen.send();
    await screen.send(true);
    expect(gateway.sent.map((body) => body.message)).toEqual(['hola', 'hola']);
    expect(gateway.sent[0].request_id).not.toBe(gateway.sent[1].request_id);
  });

  it('reads typed inputs as a JSON object and refuses anything else, without sending', async () => {
    const { screen, gateway } = world();
    await screen.start();
    screen.setField('message', 'hola');
    screen.setField('inputsText', '[1]');
    await screen.send();
    expect(screen.getState().errorCode).toBe(ErrInputsInvalid.code);
    screen.setField('inputsText', '{oops');
    await screen.send();
    expect(screen.getState().errorCode).toBe(ErrInputsInvalid.code);
    expect(gateway.sent).toEqual([]);
    screen.setField('inputsText', '{"user_goal":"x"}');
    await screen.send();
    expect(gateway.sent[0].inputs).toEqual({ user_goal: 'x' });
    expect(screen.getState().errorCode).toBeUndefined();
  });

  it('says there is no session when none is started, and keeps the code of a failed start', async () => {
    const { screen, gateway } = world();
    await screen.send();
    expect(screen.getState().errorCode).toBe(ErrNoSession.code);
    gateway.failWith = ErrAgentUnreachable;
    await screen.start();
    expect(screen.getState()).toMatchObject({ sessionStatus: 'none', errorCode: ErrStartSessionFailed.code });
  });

  it('treats every profile alike: a name the service does not know is sent, not refused here', async () => {
    const { screen, gateway } = world();
    await screen.start();
    screen.setField('profile', 'anything-else');
    screen.setField('message', 'hola');
    await screen.send();
    expect(gateway.sent[0].profile).toBe('anything-else');
  });

  it('ends the session and ignores a return mode that is not one of the three', async () => {
    const { screen } = world();
    await screen.start();
    screen.setField('returnMode', 'weird');
    expect(screen.getState().form.returnMode).toBe('default');
    screen.setField('returnMode', 'full');
    expect(screen.getState().form.returnMode).toBe('full');
    await screen.end();
    expect(screen.getState()).toMatchObject({ sessionStatus: 'none', sessionId: undefined });
  });
});

describe('the profile dropdown of the Testing screen', () => {
  it('lists the enabled profiles by their public name, and starts on default-default: a message always names a profile', async () => {
    const { screen } = world();
    expect(screen.getState().profiles).toEqual({ status: 'loading', options: [] });
    await screen.loadProfiles();
    expect(screen.getState().profiles).toEqual({
      status: 'ready',
      options: [
        { name: 'default-chat', token: 'tok-chat' },
        { name: 'default-default', token: '' },
        { name: 'dynamics-special', token: 'tok-special' },
        { name: 'robot-nameless_token', token: '' },
      ],
    });
    expect(screen.getState().form).toMatchObject({ profile: 'default-default', token: '' });
  });

  it('fills in the token of the profile that is chosen, clears it for no profile, and lets it be typed over', async () => {
    const { screen, gateway } = world();
    await screen.loadProfiles();
    screen.setField('profile', 'default-chat');
    expect(screen.getState().form).toMatchObject({ profile: 'default-chat', token: 'tok-chat' });
    screen.setField('profile', 'dynamics-special');
    expect(screen.getState().form).toMatchObject({ profile: 'dynamics-special', token: 'tok-special' });
    screen.setField('token', 'typed-by-hand');
    expect(screen.getState().form.token).toBe('typed-by-hand');
    screen.setField('profile', 'default-default');
    expect(screen.getState().form).toMatchObject({ profile: 'default-default', token: '' });
    screen.setField('profile', 'default-chat');
    await screen.start();
    screen.setField('message', 'hola');
    await screen.send();
    expect(gateway.sent[0]).toMatchObject({ profile: 'default-chat', token: 'tok-chat' });
  });

  it('does not send when the profile is emptied: it says ProfileRequired and calls nothing', async () => {
    const { screen, gateway } = world();
    await screen.start();
    screen.setField('profile', '');
    screen.setField('message', 'hola');
    await screen.send();
    expect(screen.getState().errorCode).toBe(ErrProfileRequired.code);
    expect(gateway.sent).toEqual([]);
    expect(screen.getState().currentTraceId).toBeUndefined();
  });

  it('when the list is unavailable (the Dashboard switch is off) keeps what is typed, and says so', async () => {
    const gateway = new FakePublicGateway();
    const logger = new FakeLogger();
    const ids = new FakeIds();
    const follower = new FollowTraceService(new FakeTraceStream(), logger);
    const off: ReadViewPort = { execute: async () => err({ code: 'ReadViewFailed', cause: ErrSwitchOff }) };
    const screen = new TestingScreenService(new StartSessionService(gateway, new FakeClock(), logger), new SendMessageService(gateway, new FakeClock(250), ids, logger), new EndSessionService(gateway, new FakeClock(), logger), follower, off, ids, logger);
    await screen.loadProfiles();
    expect(screen.getState().profiles).toEqual({ status: 'unavailable', options: [] });
    screen.setField('token', 'typed');
    screen.setField('profile', 'anything');
    expect(screen.getState().form).toMatchObject({ profile: 'anything', token: 'typed' });
  });

  it('says failed, not unavailable, for any other failure, and reads an unexpected content as no profile', async () => {
    const gateway = new FakePublicGateway();
    const logger = new FakeLogger();
    const ids = new FakeIds();
    const follower = new FollowTraceService(new FakeTraceStream(), logger);
    const down: ReadViewPort = { execute: async () => err({ code: 'ReadViewFailed', cause: ErrAgentUnreachable }) };
    const odd: ReadViewPort = { execute: async () => ok({ view: 'profiles', content: { surprise: true } as never }) };
    const make = (view: ReadViewPort) => new TestingScreenService(new StartSessionService(gateway, new FakeClock(), logger), new SendMessageService(gateway, new FakeClock(250), ids, logger), new EndSessionService(gateway, new FakeClock(), logger), follower, view, ids, logger);
    const failing = make(down);
    await failing.loadProfiles();
    expect(failing.getState().profiles.status).toBe('failed');
    const unexpected = make(odd);
    await unexpected.loadProfiles();
    expect(unexpected.getState().profiles).toEqual({ status: 'ready', options: [] });
  });
});
