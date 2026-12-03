import { describe, expect, it } from 'vitest';
import { ErrAgentUnreachable } from '@/application/errors/shared';
import { ErrFollowTraceFailed, ErrForgetTracesFailed, ErrListTracesFailed, ErrReadTraceFailed } from '@/application/errors/trace';
import { FollowTraceService } from '@/application/services/trace/follow-trace.service';
import { ForgetTracesService } from '@/application/services/trace/forget-traces.service';
import { ListTracesService } from '@/application/services/trace/list-traces.service';
import { ReadTraceService } from '@/application/services/trace/read-trace.service';
import { ErrTraceEventInvalid, ErrTraceIdInvalid } from '@/domain/trace/errors';
import { FakeLogger, FakeTraceGateway, FakeTraceStream, wireEvent } from '../../fakes/ports';

const story = [
  wireEvent(1, 'message_accepted', 'message', '', { profile: 'special', flow: 'special', steps: ['triage', 'draft_writer'] }),
  wireEvent(2, 'step_started', 'triage/1', 'triage', { reads: { user_message: 'hola' } }),
  wireEvent(3, 'step_ended', 'triage/1', 'triage', { status: 'ok', duration_ms: 5 }),
  wireEvent(4, 'step_started', 'draft_writer/1', 'draft_writer', { reads: {} }),
  wireEvent(5, 'step_ended', 'draft_writer/1', 'draft_writer', { status: 'ok', duration_ms: 5 }),
  wireEvent(6, 'message_ended', 'message', '', { duration_ms: 50, total_tokens: 10 }),
];

describe('FollowTraceService', () => {
  it('opens the stream from the start, then grows the tree event by event', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    const states: string[] = [];
    follower.subscribe(() => states.push(follower.getState().status));
    follower.follow('msg-1');
    expect(stream.last).toMatchObject({ traceId: 'msg-1', afterSeq: 0 });
    expect(follower.getState()).toMatchObject({ status: 'waiting', tree: undefined });

    stream.last.listener.onEvent(story[0]);
    expect(follower.getState().tree?.steps.map((step) => step.status)).toEqual(['pending', 'pending']);
    stream.last.listener.onEvent(story[1]);
    expect(follower.getState().tree?.steps.map((step) => step.status)).toEqual(['running', 'pending']);
    for (const event of story.slice(2)) stream.last.listener.onEvent(event);
    stream.last.listener.onEnd();

    const state = follower.getState();
    expect(state.status).toBe('ended');
    expect(state.tree?.status).toBe('completed');
    expect(state.tree?.steps.map((step) => step.status)).toEqual(['ended', 'ended']);
    expect(states).toEqual(['waiting', 'following', 'following', 'following', 'following', 'following', 'following', 'ended']);
  });

  it('ignores an event it has already seen (a reconnect that replays)', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    stream.last.listener.onEvent(story[0]);
    stream.last.listener.onEvent(story[1]);
    stream.last.listener.onEvent(story[1]);
    stream.last.listener.onEvent(story[0]);
    expect(follower.getState().tree?.lastSeq).toBe(2);
  });

  it('reconnects after the last event it has seen, keeping the tree', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    stream.last.listener.onEvent(story[0]);
    stream.last.listener.onEvent(story[1]);
    stream.last.listener.onFailure('Dropped');
    expect(follower.getState()).toMatchObject({ status: 'failed', errorCode: 'Dropped' });
    follower.retry();
    expect(stream.opened).toHaveLength(2);
    expect(stream.opened[0].closed).toBe(true);
    expect(stream.last.afterSeq).toBe(2);
    expect(follower.getState()).toMatchObject({ status: 'waiting' });
    expect(follower.getState().tree?.lastSeq).toBe(2);
    stream.last.listener.onEvent(story[2]);
    expect(follower.getState().status).toBe('following');
  });

  it('closes the stream of the message before it when a new one is followed, and ignores a late event of the old one', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    const old = stream.last;
    follower.follow('msg-2');
    expect(old.closed).toBe(true);
    old.listener.onEvent(story[0]);
    expect(follower.getState().tree).toBeUndefined();
    stream.last.listener.onEvent(wireEvent(1, 'message_accepted', 'message', '', { steps: ['a'] }, 'msg-2'));
    expect(follower.getState()).toMatchObject({ traceId: 'msg-2', status: 'following' });
  });

  it('says when the service forgot the message, and when the stream failed with no code', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    stream.last.listener.onLost();
    expect(follower.getState().status).toBe('lost');
    follower.follow('msg-1');
    stream.last.listener.onFailure('');
    expect(follower.getState().errorCode).toBe(ErrFollowTraceFailed.code);
  });

  it('refuses an id that is not one and opens nothing', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('not valid/id');
    expect(follower.getState()).toMatchObject({ status: 'failed', errorCode: ErrTraceIdInvalid.code });
    expect(stream.opened).toEqual([]);
  });

  it('skips an event the domain refuses and keeps going, logging only a code', () => {
    const stream = new FakeTraceStream();
    const logger = new FakeLogger();
    const follower = new FollowTraceService(stream, logger);
    follower.follow('msg-1');
    stream.last.listener.onEvent(story[0]);
    stream.last.listener.onEvent({ ...story[1], type: 'made_up', data: { secret: 'my words' } });
    stream.last.listener.onEvent(story[2]);
    expect(follower.getState().tree?.lastSeq).toBe(3);
    expect(logger.lines[0]).toMatchObject({ event: 'trace.event_refused', fields: { code: ErrTraceEventInvalid.code } });
    expect(JSON.stringify(logger.lines)).not.toContain('my words');
  });

  it('forgets what it followed when stopped', () => {
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    stream.last.listener.onEvent(story[0]);
    follower.stop();
    expect(stream.last.closed).toBe(true);
    expect(follower.getState()).toMatchObject({ status: 'idle', tree: undefined, traceId: undefined });
  });
});

describe('ReadTraceService', () => {
  it('builds the same tree from all the events of a finished message as the live reader ends with', async () => {
    const gateway = new FakeTraceGateway();
    gateway.events = story;
    const stream = new FakeTraceStream();
    const follower = new FollowTraceService(stream, new FakeLogger());
    follower.follow('msg-1');
    for (const event of story) stream.last.listener.onEvent(event);
    const read = await new ReadTraceService(gateway).execute({ traceId: 'msg-1' });
    expect(read.ok && read.value.tree).toEqual(follower.getState().tree);
  });

  it('refuses a bad id and an event the domain refuses, and wraps a failure', async () => {
    const gateway = new FakeTraceGateway();
    const service = new ReadTraceService(gateway);
    expect((await service.execute({ traceId: 'a b' })).ok).toBe(false);
    gateway.events = [{ ...story[0], type: 'made_up' }];
    const refused = await service.execute({ traceId: 'msg-1' });
    expect(!refused.ok && refused.error).toEqual({ code: ErrReadTraceFailed.code, cause: ErrTraceEventInvalid });
    gateway.failWith = ErrAgentUnreachable;
    const failed = await service.execute({ traceId: 'msg-1' });
    expect(!failed.ok && failed.error).toEqual({ code: ErrReadTraceFailed.code, cause: ErrAgentUnreachable });
  });
});

describe('ListTraces and ForgetTraces', () => {
  it('lists, for a session, and wraps a failure', async () => {
    const gateway = new FakeTraceGateway();
    const list = new ListTracesService(gateway);
    const listed = await list.execute({ sessionId: 'sess-9' });
    expect(listed.ok && listed.value.traces[0].sessionId).toBe('sess-9');
    gateway.failWith = ErrAgentUnreachable;
    const failed = await list.execute({});
    expect(!failed.ok && failed.error.code).toBe(ErrListTracesFailed.code);
  });

  it('forgets one trace or all, and checks the id', async () => {
    const gateway = new FakeTraceGateway();
    const forget = new ForgetTracesService(gateway);
    const one = await forget.execute({ traceId: 'msg-1' });
    const all = await forget.execute({});
    expect(one.ok && one.value.count).toBe(1);
    expect(all.ok && all.value.count).toBe(5);
    expect(gateway.forgotten).toEqual(['msg-1', undefined]);
    const bad = await forget.execute({ traceId: '../x' });
    expect(!bad.ok && bad.error).toBe(ErrTraceIdInvalid);
    gateway.failWith = ErrAgentUnreachable;
    const failed = await forget.execute({});
    expect(!failed.ok && failed.error.code).toBe(ErrForgetTracesFailed.code);
  });
});
