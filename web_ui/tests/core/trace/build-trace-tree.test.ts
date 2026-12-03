import { describe, expect, it } from 'vitest';
import { buildTraceTree } from '@/domain/trace/operations/build-trace-tree';
import { findStoppedNode } from '@/domain/trace/operations/find-stopped-node';
import { linkStepInputs } from '@/domain/trace/operations/link-step-inputs';
import { EventScript } from '../../fakes/trace-events';

const FLOW = ['triage', 'project_manager', 'safety_gate', 'draft_writer'];

function fullMessage(): EventScript {
  return new EventScript()
    .accepted(FLOW)
    .stepStarted('triage', { user_message: 'hola' })
    .modelCall('triage', 1, 'model-a')
    .stepWrote('triage', { user_goal: 'greet', task_category: 'chat' })
    .stepEnded('triage')
    .stepStarted('project_manager', { user_goal: 'greet' })
    .modelCall('project_manager', 1, 'model-b')
    .toolCall('project_manager', 1, 'customer_orders')
    .stepWrote('project_manager', { actions: [] })
    .stepEnded('project_manager')
    .stepStarted('safety_gate', { actions: [] })
    .stepEnded('safety_gate')
    .stepStarted('draft_writer', { user_goal: 'greet', actions: [] })
    .modelCall('draft_writer', 1, 'model-b')
    .stepEnded('draft_writer')
    .ended();
}

describe('buildTraceTree: a full message', () => {
  const tree = buildTraceTree(fullMessage().events);

  it('has the steps of the flow in order, all ended, and the message totals', () => {
    expect(tree.steps.map((step) => step.name)).toEqual(FLOW);
    expect(tree.steps.map((step) => step.status)).toEqual(['ended', 'ended', 'ended', 'ended']);
    expect(tree.steps.map((step) => step.index)).toEqual([1, 2, 3, 4]);
    expect(tree).toMatchObject({ status: 'completed', ended: true, profile: 'special', flow: 'special', snapshotVersion: 7, profileHash: 'abc', durationMs: 900, totalTokens: 300, modelCalls: 2 });
    expect(tree.stop).toBeUndefined();
    expect(findStoppedNode(tree)).toBeUndefined();
  });

  it('puts the calls of a step under it, with the model that answered, the tool and the numbers', () => {
    const manager = tree.steps[1];
    expect(manager.children.map((call) => [call.kind, call.name])).toEqual([
      ['model_call', 'model-b'],
      ['tool_call', 'customer_orders'],
    ]);
    expect(manager.children[0]).toMatchObject({ status: 'ended', totalTokens: 120, costUsd: 0.002, durationMs: 400 });
    expect(manager.durationMs).toBe(25);
    expect(manager.reads).toEqual(['user_goal']);
    expect(manager.wrote).toEqual(['actions']);
  });

  it('keeps the request without the token and the response', () => {
    expect(tree.request).toEqual({ message: 'hola' });
    expect(tree.response).toEqual({ success: true, response: 'hola' });
  });

  it('is the same tree whatever the order the events arrive in, and when one arrives twice', () => {
    const events = fullMessage().events;
    const shuffled = [...events].reverse().concat(events.slice(3, 8));
    expect(buildTraceTree(shuffled)).toEqual(tree);
  });
});

describe('buildTraceTree: a message that failed', () => {
  const script = new EventScript()
    .accepted(FLOW)
    .stepStarted('triage')
    .modelCall('triage', 1, 'model-a')
    .stepWrote('triage', { user_goal: 'x' })
    .stepEnded('triage')
    .stepStarted('project_manager')
    .add('step_ended', 'project_manager/1', 'project_manager', 1, { status: 'failed', failure_kind: 'RATE_LIMIT', duration_ms: 12 })
    .stopped('failure', 'a step failed', 'project_manager')
    .skipped('safety_gate', 'an earlier step failed')
    .skipped('draft_writer', 'an earlier step failed')
    .ended();
  const tree = buildTraceTree(script.events);

  it('highlights the failed step and marks the rest as not run', () => {
    expect(tree.status).toBe('failed');
    expect(tree.steps.map((step) => step.status)).toEqual(['ended', 'failed', 'skipped', 'skipped']);
    expect(findStoppedNode(tree)?.name).toBe('project_manager');
    expect(tree.steps[1]).toMatchObject({ highlighted: true, note: 'RATE_LIMIT' });
    expect(tree.stop).toEqual({ kind: 'failure', reason: 'a step failed', step: 'project_manager' });
  });

  it('marks later steps as not run even before their skipped events arrive', () => {
    const early = script.events.filter((event) => event.type !== 'step_skipped');
    expect(buildTraceTree(early).steps.map((step) => step.status)).toEqual(['ended', 'failed', 'skipped', 'skipped']);
  });
});

describe('buildTraceTree: a retry and a fallback', () => {
  const script = new EventScript()
    .accepted(['triage'])
    .stepStarted('triage')
    .add('prompt_built', 'triage/1/model/1', 'triage', 1, {})
    .add('model_call_started', 'triage/1/model/1', 'triage', 1, { model: 'model-a' })
    .add('model_retry', 'triage/1/model/1', 'triage', 1, { model: 'model-a', attempt: 1, kind: 'RATE_LIMIT' })
    .add('model_fallback', 'triage/1/model/1', 'triage', 1, { chosen_model: 'model-a', fallback_model: 'model-b' })
    .add('model_call_ended', 'triage/1/model/1', 'triage', 1, { outcome: 'ok', answered_by: 'model-b', duration_ms: 5, total_tokens: 9 })
    .add('step_attempt', 'triage/1', 'triage', 1, { attempt: 1, status: 'retry' })
    .stepStarted('triage', {}, 2)
    .modelCall('triage', 1, 'model-a', 2)
    .stepEnded('triage', 2)
    .ended();
  const tree = buildTraceTree(script.events);

  it('counts the retry and the fallback on the call and says who answered', () => {
    const [first] = tree.steps[0].children;
    expect(first).toMatchObject({ retries: 1, fallbacks: 1, name: 'model-b', status: 'ended', note: 'model-b' });
  });

  it('shows a second attempt as one more child of the same step, never as a second step', () => {
    expect(tree.steps).toHaveLength(1);
    expect(tree.steps[0].attempt).toBe(2);
    expect(tree.steps[0].children.map((call) => call.path)).toEqual(['triage/1/model/1', 'triage/2/model/1']);
  });
});

describe('buildTraceTree: a message that paused to ask the user', () => {
  const script = new EventScript()
    .accepted(FLOW)
    .stepStarted('triage')
    .stepEnded('triage')
    .stepStarted('project_manager')
    .stepEnded('project_manager')
    .stopped('paused', 'needs the order number', 'project_manager')
    .skipped('safety_gate', 'the flow is waiting for the user')
    .skipped('draft_writer', 'the flow is waiting for the user')
    .ended();
  const tree = buildTraceTree(script.events);

  it('marks the step where it asked as stopped, not failed', () => {
    expect(tree.status).toBe('stopped');
    expect(tree.steps[1]).toMatchObject({ status: 'stopped', highlighted: true, note: 'needs the order number' });
    expect(tree.steps[3].status).toBe('skipped');
  });
});

describe('buildTraceTree: a live message that grows event by event', () => {
  const events = fullMessage().events;

  it('is empty before any event, and has the pending steps after the first', () => {
    const empty = buildTraceTree([]);
    expect(empty).toMatchObject({ steps: [], status: 'running', lastSeq: 0, traceId: undefined });
    const first = buildTraceTree(events.slice(0, 1));
    expect(first.steps.map((step) => step.status)).toEqual(['pending', 'pending', 'pending', 'pending']);
    expect(first.status).toBe('running');
  });

  it('marks the running step and keeps the finished ones final', () => {
    const upToManagerCall = events.findIndex((event) => event.node === 'project_manager/1/model/1' && event.type === 'model_call_started');
    const partial = buildTraceTree(events.slice(0, upToManagerCall + 1));
    expect(partial.steps.map((step) => step.status)).toEqual(['ended', 'running', 'pending', 'pending']);
    expect(partial.steps[1].children[0]).toMatchObject({ status: 'running', name: 'model-b' });
    expect(partial.ended).toBe(false);
  });

  it('only ever gains: the tree at event n+1 never loses what the tree at event n had', () => {
    let previousFinished = 0;
    for (let length = 1; length <= events.length; length += 1) {
      const tree = buildTraceTree(events.slice(0, length));
      const finished = tree.steps.filter((step) => step.status === 'ended').length;
      expect(finished).toBeGreaterThanOrEqual(previousFinished);
      previousFinished = finished;
      expect(tree.lastSeq).toBe(length);
    }
    expect(buildTraceTree(events).status).toBe('completed');
  });

  it('is the same function for a live and a finished message: the last live tree equals the finished one', () => {
    const live = events.reduce((_, __, index) => buildTraceTree(events.slice(0, index + 1)), buildTraceTree([]));
    expect(live).toEqual(buildTraceTree(events));
  });
});

describe('buildTraceTree: other things the service says', () => {
  it('notes a cut trace', () => {
    const script = new EventScript().accepted(['triage']).add('trace_truncated', 'message', '', 0, {});
    expect(buildTraceTree(script.events).truncated).toBe(true);
  });

  it('adds a step it was not told about, in the order it appears (an old message with no list)', () => {
    const script = new EventScript().stepStarted('triage').stepStarted('later');
    expect(buildTraceTree(script.events).steps.map((step) => step.name)).toEqual(['triage', 'later']);
  });
});

describe('linkStepInputs', () => {
  it('says which earlier step really wrote each field a step reads', () => {
    const links = linkStepInputs(buildTraceTree(fullMessage().events));
    expect(links).toContainEqual({ step: 'triage', field: 'user_message', writtenBy: undefined });
    expect(links).toContainEqual({ step: 'project_manager', field: 'user_goal', writtenBy: 'triage' });
    expect(links).toContainEqual({ step: 'safety_gate', field: 'actions', writtenBy: 'project_manager' });
    expect(links).toContainEqual({ step: 'draft_writer', field: 'user_goal', writtenBy: 'triage' });
    expect(links).toContainEqual({ step: 'draft_writer', field: 'actions', writtenBy: 'project_manager' });
  });

  it('does not credit a step that was meant to write a field but did not', () => {
    const script = new EventScript()
      .accepted(['a', 'b'])
      .stepStarted('a')
      .stepEnded('a')
      .stepStarted('b', { thing: 1 })
      .stepEnded('b');
    expect(linkStepInputs(buildTraceTree(script.events))).toEqual([{ step: 'b', field: 'thing', writtenBy: undefined }]);
  });

  it('credits the step that wrote a field last', () => {
    const script = new EventScript()
      .accepted(['a', 'b', 'c'])
      .stepStarted('a')
      .stepWrote('a', { x: 1 })
      .stepEnded('a')
      .stepStarted('b')
      .stepWrote('b', { x: 2 })
      .stepEnded('b')
      .stepStarted('c', { x: 2 })
      .stepEnded('c');
    expect(linkStepInputs(buildTraceTree(script.events))).toEqual([{ step: 'c', field: 'x', writtenBy: 'b' }]);
  });
});
