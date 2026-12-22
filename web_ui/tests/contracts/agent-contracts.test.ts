import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { agentEnvelopeSchema, sessionStartDataSchema } from '@/contracts/agent/envelope.contract';
import { agentPromptPreviewSchema, agentViewSchema } from '@/contracts/agent/dashboard.contract';
import { agentDefinitionResultSchema } from '@/contracts/agent/definitions.contract';
import { agentForgetSchema, agentTraceEventsSchema, agentTraceListSchema } from '@/contracts/agent/trace.contract';
import { API_ERROR_CODES, errorResponseSchema } from '@/contracts/api/v1/errors.contract';
import * as shared from '@/application/errors/shared';
import * as testing from '@/application/errors/testing';
import * as trace from '@/application/errors/trace';
import * as dashboard from '@/application/errors/dashboard';
import * as definitions from '@/application/errors/definitions';
import * as traceDomain from '@/domain/trace/errors';
import * as testingDomain from '@/domain/testing/errors';
import * as dashboardDomain from '@/domain/dashboard/errors';
import * as definitionsDomain from '@/domain/definitions/errors';
import { buildTraceTree } from '@/domain/trace/operations/build-trace-tree';
import { newTraceEvent } from '@/domain/trace/entities/trace-event';
import { VIEW_NAMES } from '@/domain/dashboard/rules';
import { traceStreamEventSchema, traceTreeResponseSchema } from '@/contracts/api/v1/traces/traces.contract';
import { recorded, recordedText } from '../fakes/fake-agent';

// One conformance test of each contract of the service against a recorded real answer.

describe('the recorded answers of the service match the contracts', () => {
  it('has the envelope on every answer of a public route', () => {
    for (const name of ['session-start', 'session-message', 'session-end']) {
      expect(agentEnvelopeSchema.safeParse(recorded(name).json).success, name).toBe(true);
    }
    const start = agentEnvelopeSchema.parse(recorded('session-start').json);
    expect(sessionStartDataSchema.parse(start.data).session_id).toBe('session-1');
  });

  it('lists the messages kept', () => {
    const list = agentTraceListSchema.parse(recorded('traces-list').json);
    expect(list.data.traces[0]).toMatchObject({ session_id: 'session-1', status: 'ended' });
  });

  it('reads the events of a message, and the events after a sequence number', () => {
    const all = agentTraceEventsSchema.parse(recorded('trace-events').json);
    expect(all.data.ended).toBe(true);
    expect(all.data.events).toHaveLength(all.data.last_seq);
    expect(agentTraceEventsSchema.safeParse(recorded('trace-events-after').json).success).toBe(true);
  });

  it('forgets a trace', () => {
    expect(agentForgetSchema.parse(recorded('traces-forget-one').json).data.count).toBe(1);
  });

  it('reads every view of the closed list, one entry and the prompt preview', () => {
    for (const view of VIEW_NAMES) expect(agentViewSchema.safeParse(recorded(`dashboard-${view}`).json).success, view).toBe(true);
    expect(agentViewSchema.safeParse(recorded('dashboard-profile-entry').json).success).toBe(true);
    const preview = agentPromptPreviewSchema.parse(recorded('dashboard-prompt-preview').json);
    expect(preview.data.content.prompt.length).toBeGreaterThan(100);
  });

  it('answers the admin routes in one shape, a refusal included', () => {
    for (const name of ['admin-list-profile', 'admin-read-profile', 'admin-read-prompt', 'admin-dependents', 'admin-create', 'admin-create-exists', 'admin-remove']) {
      expect(agentDefinitionResultSchema.safeParse(recorded(name).json).success, name).toBe(true);
    }
    expect(recorded('admin-create-exists').status).toBe(409);
    expect(agentDefinitionResultSchema.parse(recorded('admin-create-exists').json).data.error_code).toBe('DEFINITION_EXISTS');
  });

  it('answers a pack that does not exist, and a message with no profile, inside a 200 with their own codes', () => {
    const missing = agentDefinitionResultSchema.parse(recorded('admin-pack-not-found').json);
    expect(missing.data.error_code).toBe('PACK_NOT_FOUND');
    const noProfile = agentEnvelopeSchema.parse(recorded('session-message-no-profile').json);
    expect((noProfile.data as { error_code?: string }).error_code).toBe('PROFILE_REQUIRED');
  });

  it('gives every entry of the profiles, flows and steps views its pack, and one view per pack to the four others', () => {
    for (const view of ['profiles', 'flows', 'steps']) {
      const content = (recorded(`dashboard-${view}`).json as { data: { content: { pack?: string; local_name?: string }[] } }).data.content;
      expect(content.length, view).toBeGreaterThan(0);
      expect(content.every((entry) => typeof entry.pack === 'string' && typeof entry.local_name === 'string'), view).toBe(true);
    }
    for (const view of ['models', 'prompts', 'schemas']) {
      const content = (recorded(`dashboard-${view}`).json as { data: { content: { by_pack?: Record<string, unknown> } } }).data.content;
      expect(Object.keys(content.by_pack ?? {}), view).toEqual(['default', 'dynamics', 'robot']);
    }
    const configuration = (recorded('dashboard-configuration').json as { data: { content: { packs: string[] } } }).data.content;
    expect(configuration.packs).toEqual(['default', 'dynamics', 'robot']);
  });

  it('answers a route whose switch is off like a route that is not there, not like a thing that is not there', () => {
    for (const name of ['off-traces', 'off-dashboard', 'off-admin', 'off-openapi']) {
      expect(recorded(name)).toEqual({ status: 404, json: { detail: 'Not Found' } });
    }
    expect(recorded('admin-wrong-token').status).toBe(401);
  });

  it('streams the events as `id` and `data` lines and ends with an `end` event', () => {
    const text = recordedText('trace-stream.txt');
    const datas = [...text.matchAll(/^data: (.*)$/gm)].map((match) => JSON.parse(match[1]) as unknown);
    const events = datas.filter((data) => traceStreamEventSchema.safeParse(data).success);
    expect(events.length).toBe(agentTraceEventsSchema.parse(recorded('trace-events').json).data.events.length);
    expect(text).toContain('event: end');
  });
});

describe('what the page builds from the recorded events', () => {
  const events = agentTraceEventsSchema.parse(recorded('trace-events').json).data.events.map((raw) => {
    const made = newTraceEvent({ traceId: raw.trace_id, seq: raw.seq, tMs: raw.t_ms, type: raw.type, step: raw.step, attempt: raw.attempt, node: raw.node, data: raw.data });
    if (!made.ok) throw new Error(`the domain refused a real event: ${raw.type} ${made.error.code}`);
    return made.value;
  });

  it('is accepted by the domain, event by event, whatever the service really writes', () => {
    expect(events.length).toBeGreaterThan(20);
  });

  it('is the whole flow, every step ended, with the calls under their steps', () => {
    const tree = buildTraceTree(events);
    expect(tree.status).toBe('completed');
    expect(tree.steps.map((step) => step.name)).toEqual(['triage_specialist', 'project_manager', 'safety_quality_gatekeeper', 'action_executor', 'draft_writer', 'editor_in_chief']);
    expect(tree.steps.every((step) => step.status === 'ended')).toBe(true);
    expect(tree.steps[0].children.some((call) => call.kind === 'model_call' && call.status === 'ended')).toBe(true);
    expect(tree.modelCalls).toBe(5);
    expect(tree.request).toMatchObject({ message: 'hola', client: 'web_ui' });
    expect(tree.request).not.toHaveProperty('token');
  });

  it('crosses the wire as the contract says', () => {
    const tree = JSON.parse(JSON.stringify({ tree: buildTraceTree(events), events })) as unknown;
    expect(traceTreeResponseSchema.safeParse(tree).success).toBe(true);
  });
});

describe('the error codes of the API', () => {
  it('list every sentinel of the application and the domain, so no failure reaches the browser as an unknown code', () => {
    const sentinels = [shared, testing, trace, dashboard, definitions, traceDomain, testingDomain, dashboardDomain, definitionsDomain]
      .flatMap((module) => Object.values(module))
      .filter((value): value is { code: string } => typeof value === 'object' && value !== null && 'code' in value)
      .map((value) => value.code);
    expect(sentinels.length).toBeGreaterThan(40);
    expect(sentinels.filter((code) => !(API_ERROR_CODES as readonly string[]).includes(code))).toEqual([]);
  });

  it('are the whole body of an error: the code, the code under it and a refused chain, nothing else', () => {
    expect(errorResponseSchema.safeParse({ error: { code: 'ReadViewFailed', cause: 'SwitchOff' } }).success).toBe(true);
    expect(errorResponseSchema.safeParse({ error: { code: 'ChainRolledBack', chain: { refused: 'profile/x', refusalCode: 'AgentRejected', rolledBack: [], stuck: [] } } }).success).toBe(true);
    expect(errorResponseSchema.safeParse({ error: { code: 'ReadViewFailed', message: 'the service said x' } }).success).toBe(false);
    expect(errorResponseSchema.safeParse({ error: { code: 'NotACode' } }).success).toBe(false);
  });

  it('keeps a recording for every answer the tests rely on', () => {
    const files = readdirSync(resolve(__dirname, 'recorded'));
    expect(files.length).toBeGreaterThan(30);
  });
});
