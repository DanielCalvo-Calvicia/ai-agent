import { describe, expect, it } from 'vitest';
import { newTraceEvent } from '@/domain/trace/entities/trace-event';
import { ErrEventSeqInvalid, ErrNodePathInvalid, ErrTraceEventInvalid, ErrTraceIdInvalid } from '@/domain/trace/errors';
import { newEventSeq } from '@/domain/trace/value-objects/event-seq';
import { newNodePath, nodeSegments } from '@/domain/trace/value-objects/node-path';
import { newTraceId } from '@/domain/trace/value-objects/trace-id';
import { ErrMessageTextInvalid, ErrPauseIdInvalid, ErrProfileNameInvalid, ErrSessionIdInvalid } from '@/domain/testing/errors';
import { newMessageText } from '@/domain/testing/value-objects/message-text';
import { newPauseId } from '@/domain/testing/value-objects/pause-id';
import { newProfileName } from '@/domain/testing/value-objects/profile-name';
import { newSessionId } from '@/domain/testing/value-objects/session-id';
import { ErrPromptSelectionInvalid, ErrViewNameInvalid } from '@/domain/dashboard/errors';
import { newPromptSelection } from '@/domain/dashboard/value-objects/prompt-selection';
import { newViewName } from '@/domain/dashboard/value-objects/view-name';
import { VIEW_NAMES } from '@/domain/dashboard/rules';
import { ErrDefinitionKindInvalid, ErrDefinitionNameInvalid, ErrDefinitionPackInvalid, ErrTagInvalid } from '@/domain/definitions/errors';
import { isTaggedName, taggedName } from '@/domain/definitions/operations/tagged-name';
import { orderChain } from '@/domain/definitions/operations/order-chain';
import { newDefinitionKind, isEditableKind } from '@/domain/definitions/value-objects/definition-kind';
import { newDefinitionName } from '@/domain/definitions/value-objects/definition-name';
import { newPackFor } from '@/domain/definitions/value-objects/definition-pack';
import { newTag } from '@/domain/definitions/value-objects/tag';

function errorOf<T>(result: { ok: boolean; error?: unknown; value?: T }): unknown {
  return result.ok ? undefined : result.error;
}

describe('trace value objects', () => {
  it('accepts an id of letters, digits, dot, underscore and hyphen, and refuses the rest', () => {
    expect(newTraceId('3f2b-9c.A_1').ok).toBe(true);
    for (const bad of ['', 'a b', 'a/b', 'x'.repeat(129), 'ñ']) expect(errorOf(newTraceId(bad))).toBe(ErrTraceIdInvalid);
  });

  it('accepts a whole sequence number from 1', () => {
    expect(newEventSeq(1).ok).toBe(true);
    for (const bad of [0, -1, 1.5, Number.NaN]) expect(errorOf(newEventSeq(bad))).toBe(ErrEventSeqInvalid);
  });

  it('splits a node path into its segments and refuses an empty one', () => {
    const path = newNodePath('triage/1/model/2');
    expect(path.ok && nodeSegments(path.value)).toEqual(['triage', '1', 'model', '2']);
    for (const bad of ['', 'a//b', '/a', 'a/ ']) expect(errorOf(newNodePath(bad))).toBe(ErrNodePathInvalid);
  });

  it('builds an event only from a closed type, a time and an attempt', () => {
    const base = { traceId: 't1', seq: 1, tMs: 0, type: 'step_started', step: 'a', attempt: 1, node: 'a/1', data: {} };
    expect(newTraceEvent(base).ok).toBe(true);
    expect(errorOf(newTraceEvent({ ...base, type: 'made_up' }))).toBe(ErrTraceEventInvalid);
    expect(errorOf(newTraceEvent({ ...base, tMs: -1 }))).toBe(ErrTraceEventInvalid);
    expect(errorOf(newTraceEvent({ ...base, attempt: 1.5 }))).toBe(ErrTraceEventInvalid);
    expect(errorOf(newTraceEvent({ ...base, seq: 0 }))).toBe(ErrEventSeqInvalid);
    expect(errorOf(newTraceEvent({ ...base, traceId: '' }))).toBe(ErrTraceIdInvalid);
    expect(errorOf(newTraceEvent({ ...base, node: '' }))).toBe(ErrNodePathInvalid);
  });
});

describe('testing value objects', () => {
  it('accepts the ids a session and a pause have', () => {
    expect(newSessionId('a1b2:c3-d4').ok).toBe(true);
    expect(errorOf(newSessionId(''))).toBe(ErrSessionIdInvalid);
    expect(errorOf(newSessionId('a b'))).toBe(ErrSessionIdInvalid);
    expect(newPauseId('p-1').ok).toBe(true);
    expect(errorOf(newPauseId('x'.repeat(129)))).toBe(ErrPauseIdInvalid);
  });

  it('accepts the profile names of the service, including a tagged one, and refuses the rest', () => {
    for (const good of ['default', 'default-chat', 'dynamics-dynamics_fast', 'dynamics-special_v1_0', '0x']) expect(newProfileName(good).ok).toBe(true);
    for (const bad of ['', 'Special', '-hidden', '_hidden', 'special_v1.0', 'with space', 'x'.repeat(65)]) expect(errorOf(newProfileName(bad))).toBe(ErrProfileNameInvalid);
  });

  it('refuses a blank message and keeps the text as typed', () => {
    const text = newMessageText('  hola  ');
    expect(text.ok && text.value).toBe('  hola  ');
    expect(errorOf(newMessageText('   '))).toBe(ErrMessageTextInvalid);
    expect(errorOf(newMessageText('x'.repeat(10001)))).toBe(ErrMessageTextInvalid);
  });
});

describe('dashboard value objects', () => {
  it('knows the ten views and no other', () => {
    expect(VIEW_NAMES).toHaveLength(10);
    for (const view of VIEW_NAMES) expect(newViewName(view).ok).toBe(true);
    expect(errorOf(newViewName('secrets'))).toBe(ErrViewNameInvalid);
    expect(errorOf(newViewName('../admin'))).toBe(ErrViewNameInvalid);
  });

  it('needs a valid profile and step for a prompt preview', () => {
    expect(newPromptSelection('special', 'draft_writer').ok).toBe(true);
    expect(errorOf(newPromptSelection('', 'draft_writer'))).toBe(ErrPromptSelectionInvalid);
    expect(errorOf(newPromptSelection('special', 'a/b'))).toBe(ErrPromptSelectionInvalid);
  });
});

describe('definitions: the tag rules', () => {
  it('accepts v<major>-<minor> and refuses everything else, the dot included', () => {
    for (const good of ['v1-0', 'v0-1', 'v12-345', 'v1-10']) expect(newTag(good).ok).toBe(true);
    for (const bad of ['', 'v1.0', '1-0', 'v1', 'v01-0', 'v1-00', 'V1-0', 'v1-0 ', 'v-1-0', 'v10000-0']) expect(errorOf(newTag(bad))).toBe(ErrTagInvalid);
  });

  it('names the new version <name>_<tag>, and a prompt file keeps its extension', () => {
    const tag = newTag('v1-0');
    if (!tag.ok) throw new Error('tag');
    expect(taggedName('flow', 'special', tag.value)).toBe('special_v1-0');
    expect(taggedName('profile', 'special', tag.value)).toBe('special_v1_0');
    expect(taggedName('prompt', 'prompts/1_triage.txt', tag.value)).toBe('prompts/1_triage_v1-0.txt');
    expect(taggedName('prompt', 'prompts/noextension', tag.value)).toBe('prompts/noextension_v1-0');
  });

  it('knows a tagged name, so only a version made on the page can be removed', () => {
    expect(isTaggedName('flow', 'special_v1-0')).toBe(true);
    expect(isTaggedName('profile', 'special_v1_0')).toBe(true);
    expect(isTaggedName('profile', 'special_v1-0')).toBe(false);
    expect(isTaggedName('profile', 'special')).toBe(false);
    expect(isTaggedName('profile', 'special_v1.0')).toBe(false);
    expect(isTaggedName('flow', 'v1-0')).toBe(false);
    expect(isTaggedName('prompt', 'prompts/1_triage_v1-0.txt')).toBe(true);
    expect(isTaggedName('prompt', 'prompts/1_triage.txt')).toBe(false);
  });

  it('knows the kinds and which are editable', () => {
    for (const kind of ['profile', 'flow', 'step', 'model_set', 'mcp_server', 'prompt']) {
      const made = newDefinitionKind(kind);
      expect(made.ok && isEditableKind(made.value)).toBe(true);
    }
    for (const kind of ['state_fields', 'price_list']) {
      const made = newDefinitionKind(kind);
      expect(made.ok && isEditableKind(made.value)).toBe(false);
    }
    expect(errorOf(newDefinitionKind('cheese'))).toBe(ErrDefinitionKindInvalid);
  });

  it('refuses a name that could leave its folder', () => {
    expect(newDefinitionName('profile', 'special_v1_0').ok).toBe(true);
    expect(newDefinitionName('flow', 'special_v1-0').ok).toBe(true);
    expect(errorOf(newDefinitionName('profile', 'special_v1-0'))).toBe(ErrDefinitionNameInvalid);
    expect(newDefinitionName('prompt', 'prompts/1_triage.txt').ok).toBe(true);
    expect(errorOf(newDefinitionName('profile', 'a/b'))).toBe(ErrDefinitionNameInvalid);
    expect(errorOf(newDefinitionName('prompt', 'prompts/../x.txt'))).toBe(ErrDefinitionNameInvalid);
    expect(errorOf(newDefinitionName('profile', ''))).toBe(ErrDefinitionNameInvalid);
  });

  it('names a pack with lower-case letters, digits and `_` only, and a price list has none', () => {
    for (const good of ['default', 'dynamics', 'robot', 'my_pack2']) expect(newPackFor('profile', good).ok).toBe(true);
    for (const bad of ['', 'Default', 'a-b', 'a/b', '_x', 'x'.repeat(65)]) expect(errorOf(newPackFor('flow', bad))).toBe(ErrDefinitionPackInvalid);
    expect(newPackFor('price_list', '')).toEqual({ ok: true, value: '' });
    expect(newPackFor('price_list', 'whatever')).toEqual({ ok: true, value: '' });
  });

  it('orders a chain by what is used first, once each, and leaves out the kinds that have no copy', () => {
    const ordered = orderChain([
      { kind: 'profile', name: 'p' },
      { kind: 'flow', name: 'f' },
      { kind: 'step', name: 's' },
      { kind: 'profile', name: 'p' },
      { kind: 'model_set', name: 'm' },
      { kind: 'prompt', name: 'x' },
    ]);
    expect(ordered.map((entry) => `${entry.kind}/${entry.name}`)).toEqual(['prompt/x', 'step/s', 'flow/f', 'profile/p']);
  });
});
