import { CALL_KINDS, NODE_SEPARATOR, type TraceNodeKind, type TraceNodeStatus } from '../rules';
import type { TraceEvent } from '../entities/trace-event';
import type { TraceNode } from '../entities/trace-node';
import type { TraceTree } from '../entities/trace-tree';

// =============================================================================
// BUILD TRACE TREE
// =============================================================================

// The events of a message are the single source. This function turns them into the tree, for a message that
// is still running and for one that has finished, so the two cannot differ: a running message is just a tree
// with fewer events.

/** NodeDraft is a node while the tree is being built; toNode makes the final, read-only node. */
interface NodeDraft {
  path: string;
  kind: TraceNodeKind;
  name: string;
  index: number;
  status: TraceNodeStatus;
  attempt: number;
  startedMs: number | undefined;
  durationMs: number | undefined;
  retries: number;
  fallbacks: number;
  totalTokens: number | undefined;
  costUsd: number | undefined;
  reads: string[];
  wrote: string[];
  note: string | undefined;
  highlighted: boolean;
  events: { seq: number; type: string }[];
  children: NodeDraft[];
}

function newDraft(path: string, kind: TraceNodeKind, name: string, index: number): NodeDraft {
  return {
    path,
    kind,
    name,
    index,
    status: 'pending',
    attempt: 0,
    startedMs: undefined,
    durationMs: undefined,
    retries: 0,
    fallbacks: 0,
    totalTokens: undefined,
    costUsd: undefined,
    reads: [],
    wrote: [],
    note: undefined,
    highlighted: false,
    events: [],
    children: [],
  };
}

function toNode(draft: NodeDraft): TraceNode {
  return { ...draft, children: draft.children.map(toNode) };
}

function text(value: unknown): string | undefined {
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}

function count(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

function record(value: unknown): Readonly<Record<string, unknown>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value) ? (value as Readonly<Record<string, unknown>>) : {};
}

function names(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((entry): entry is string => typeof entry === 'string') : [];
}

/** StopDraft is where the flow stopped, as the `flow_stopped` event says it. */
interface StopDraft {
  kind: string;
  reason: string;
  step: string | undefined;
}

/**
 * buildTraceTree returns the tree of a message from its events, in any order and with repeated sequence
 * numbers ignored. The steps come from `message_accepted` (so the ones not reached show as pending); the running
 * step is `running`; finished steps are final; the node where the flow stopped is highlighted and the steps
 * after it are `skipped`; a retry or a loop is one more child of the same step.
 */
export function buildTraceTree(events: readonly TraceEvent[]): TraceTree {
  const ordered = [...events].sort((first, second) => first.seq - second.seq).filter((event, position, all) => position === 0 || event.seq !== all[position - 1].seq);

  const steps = new Map<string, NodeDraft>();
  const calls = new Map<string, NodeDraft>();
  let profile: string | undefined;
  let flow: string | undefined;
  let snapshotVersion: number | undefined;
  let profileHash: string | undefined;
  let resumed = false;
  let request: unknown;
  let response: unknown;
  let stop: StopDraft | undefined;
  let ended = false;
  let durationMs: number | undefined;
  let totalTokens: number | undefined;
  let costUsd: number | undefined;
  let modelCalls: number | undefined;
  let truncated = false;

  const stepFor = (name: string): NodeDraft => {
    let draft = steps.get(name);
    if (draft === undefined) {
      draft = newDraft(name, 'step', name, steps.size + 1);
      steps.set(name, draft);
    }
    return draft;
  };

  for (const event of ordered) {
    const data = record(event.data);
    const mark = { seq: event.seq as number, type: event.type as string };
    if (event.type === 'message_accepted') {
      profile = text(data.profile);
      flow = text(data.flow);
      snapshotVersion = count(data.snapshot_version);
      profileHash = text(data.profile_hash);
      resumed = data.resumed === true;
      request = data.request;
      for (const name of names(data.steps)) stepFor(name);
      continue;
    }
    if (event.type === 'flow_stopped') {
      stop = { kind: text(data.kind) ?? 'failure', reason: text(data.reason) ?? '', step: text(data.step) ?? text(event.step) };
      continue;
    }
    if (event.type === 'response_built') {
      response = event.data;
      continue;
    }
    if (event.type === 'message_ended') {
      ended = true;
      durationMs = count(data.duration_ms);
      totalTokens = count(data.total_tokens);
      costUsd = count(data.cost_usd);
      modelCalls = count(data.model_calls);
      continue;
    }
    if (event.type === 'trace_truncated') {
      truncated = true;
      continue;
    }
    if (event.step.length === 0) continue;

    const step = stepFor(event.step);
    const segments = event.node.split(NODE_SEPARATOR);
    const kind = segments.length >= 4 ? CALL_KINDS[segments[2]] : undefined;
    if (kind !== undefined) {
      let call = calls.get(event.node);
      if (call === undefined) {
        call = newDraft(event.node, kind, '', 0);
        call.attempt = event.attempt;
        calls.set(event.node, call);
        step.children.push(call);
      }
      call.events.push(mark);
      applyCallEvent(call, event, data);
      continue;
    }
    step.events.push(mark);
    applyStepEvent(step, event, data);
  }

  const draftSteps = [...steps.values()];
  const stoppedStep = stop?.step === undefined ? undefined : steps.get(stop.step);
  if (stoppedStep !== undefined && stop !== undefined) {
    stoppedStep.highlighted = true;
    if (stop.kind !== 'failure' && stoppedStep.status !== 'failed') stoppedStep.status = 'stopped';
    if (stop.reason.length > 0 && stoppedStep.note === undefined) stoppedStep.note = stop.reason;
    for (const later of draftSteps) {
      if (later.index > stoppedStep.index && later.status === 'pending') later.status = 'skipped';
    }
  }

  let status: TraceTree['status'] = 'running';
  if (ended || stop !== undefined) {
    if (stop === undefined) status = 'completed';
    else status = stop.kind === 'failure' ? 'failed' : 'stopped';
  }
  return {
    traceId: ordered.length === 0 ? undefined : (ordered[0].traceId as string),
    profile,
    flow,
    snapshotVersion,
    profileHash,
    resumed,
    request,
    response,
    steps: draftSteps.map(toNode),
    status,
    ended,
    stop,
    durationMs,
    totalTokens,
    costUsd,
    modelCalls,
    truncated,
    lastSeq: ordered.length === 0 ? 0 : (ordered[ordered.length - 1].seq as number),
  };
}

function applyStepEvent(step: NodeDraft, event: TraceEvent, data: Readonly<Record<string, unknown>>): void {
  if (event.type === 'step_started') {
    step.status = 'running';
    step.attempt = Math.max(step.attempt, event.attempt);
    step.startedMs = step.startedMs ?? event.tMs;
    step.reads = Object.keys(record(data.reads));
  } else if (event.type === 'step_attempt') {
    step.attempt = Math.max(step.attempt, count(data.attempt) ?? event.attempt);
  } else if (event.type === 'step_state_written') {
    step.wrote = [...Object.keys(record(data.added)), ...Object.keys(record(data.changed))];
  } else if (event.type === 'step_ended') {
    step.status = data.status === 'failed' ? 'failed' : 'ended';
    step.durationMs = count(data.duration_ms);
    if (data.status === 'failed') step.note = text(data.failure_kind) ?? text(data.error_type);
  } else if (event.type === 'step_skipped') {
    step.status = 'skipped';
    step.note = text(data.reason);
  }
}

function applyCallEvent(call: NodeDraft, event: TraceEvent, data: Readonly<Record<string, unknown>>): void {
  if (event.type === 'model_call_started') {
    call.status = 'running';
    call.name = text(data.model) ?? call.name;
    call.startedMs = call.startedMs ?? event.tMs;
  } else if (event.type === 'model_call_ended') {
    call.status = data.outcome === 'failed' ? 'failed' : 'ended';
    call.name = text(data.answered_by) ?? call.name;
    call.durationMs = count(data.duration_ms);
    call.totalTokens = count(data.total_tokens);
    call.costUsd = count(data.cost_usd);
    if (data.outcome === 'failed') call.note = text(data.failure_kind);
  } else if (event.type === 'model_retry') {
    call.retries += 1;
  } else if (event.type === 'model_fallback') {
    call.fallbacks += 1;
    call.note = text(data.fallback_model) ?? call.note;
  } else if (event.type === 'tool_call_started') {
    call.status = 'running';
    call.name = text(data.tool) ?? call.name;
    call.startedMs = call.startedMs ?? event.tMs;
  } else if (event.type === 'tool_call_ended') {
    call.status = data.outcome === 'error' || data.is_error === true ? 'failed' : 'ended';
    call.name = text(data.tool) ?? call.name;
    call.durationMs = count(data.duration_ms);
    call.note = text(data.error_type);
  }
}
