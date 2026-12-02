import { newTraceEvent, type TraceEvent } from '@/domain/trace/entities/trace-event';

// A small builder for the events of a message, so the tests read like the story of the message.

export class EventScript {
  private seq = 0;
  private clock = 0;
  readonly events: TraceEvent[] = [];

  constructor(readonly traceId = 'msg-1') {}

  add(type: string, node: string, step: string, attempt: number, data: Record<string, unknown> = {}): this {
    this.seq += 1;
    this.clock += 10;
    const made = newTraceEvent({ traceId: this.traceId, seq: this.seq, tMs: this.clock, type, step, attempt, node, data });
    if (!made.ok) throw new Error(`bad test event ${type}: ${made.error.code}`);
    this.events.push(made.value);
    return this;
  }

  accepted(steps: string[], extra: Record<string, unknown> = {}): this {
    return this.add('message_accepted', 'message', '', 0, {
      profile: 'special',
      flow: 'special',
      steps,
      snapshot_version: 7,
      profile_hash: 'abc',
      resumed: false,
      request: { message: 'hola' },
      ...extra,
    });
  }

  stepStarted(step: string, reads: Record<string, unknown> = {}, attempt = 1): this {
    return this.add('step_started', `${step}/${attempt}`, step, attempt, { reads, tool_servers: [] });
  }

  stepWrote(step: string, added: Record<string, unknown>, attempt = 1): this {
    return this.add('step_state_written', `${step}/${attempt}`, step, attempt, { added, changed: {}, removed: {} });
  }

  stepEnded(step: string, attempt = 1, status = 'ok'): this {
    return this.add('step_ended', `${step}/${attempt}`, step, attempt, { status, duration_ms: 25 });
  }

  modelCall(step: string, number: number, model: string, attempt = 1): this {
    const node = `${step}/${attempt}/model/${number}`;
    this.add('prompt_built', node, step, attempt, { system: 's', user: 'u' });
    this.add('model_call_started', node, step, attempt, { model });
    return this.add('model_call_ended', node, step, attempt, {
      outcome: 'ok',
      answered_by: model,
      duration_ms: 400,
      total_tokens: 120,
      cost_usd: 0.002,
    });
  }

  toolCall(step: string, number: number, tool: string, attempt = 1): this {
    const node = `${step}/${attempt}/tool/${number}`;
    this.add('tool_call_started', node, step, attempt, { tool, arguments: {} });
    return this.add('tool_call_ended', node, step, attempt, { tool, answer: 'ok', is_error: false, outcome: 'ok', tries: 1, duration_ms: 90 });
  }

  stopped(kind: string, reason: string, step?: string): this {
    return this.add('flow_stopped', 'flow', '', 0, { kind, reason, ...(step === undefined ? {} : { step }) });
  }

  skipped(step: string, reason: string): this {
    return this.add('step_skipped', `${step}/0`, step, 0, { reason });
  }

  ended(extra: Record<string, unknown> = {}): this {
    this.add('response_built', 'message', '', 0, { success: true, response: 'hola' });
    return this.add('message_ended', 'message', '', 0, {
      duration_ms: 900,
      total_tokens: 300,
      cost_usd: 0.005,
      model_calls: 2,
      ...extra,
    });
  }
}
