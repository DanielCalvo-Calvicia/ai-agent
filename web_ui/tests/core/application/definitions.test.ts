import { describe, expect, it } from 'vitest';
import type { ChainFailureOutboundDTO } from '@/application/dtos/definitions/chain-failure.outbound';
import { ErrChainRolledBack, ErrCreateFailed, ErrKindReadOnly, ErrNotTagged, ErrRemoveFailed } from '@/application/errors/definitions';
import { ErrAgentRejected, ErrSwitchOff } from '@/application/errors/shared';
import { CreateTaggedDefinitionService } from '@/application/services/definitions/create-tagged-definition.service';
import { DefinitionFormScreenService } from '@/application/services/definitions/definition-form-screen.service';
import { ListDefinitionNamesService } from '@/application/services/definitions/list-definition-names.service';
import { ListDependentsService } from '@/application/services/definitions/list-dependents.service';
import { ReadDefinitionService } from '@/application/services/definitions/read-definition.service';
import { RemoveTaggedDefinitionService } from '@/application/services/definitions/remove-tagged-definition.service';
import { ErrTagInvalid } from '@/domain/definitions/errors';
import { proposeTag } from '@/domain/definitions/operations/propose-tag';
import { rewriteReferences } from '@/domain/definitions/operations/rewrite-references';
import { ErrDefinitionExists, FakeDefinitionsGateway, FakeLogger } from '../../fakes/ports';

function world() {
  const gateway = new FakeDefinitionsGateway();
  gateway
    .put('prompt', 'prompts/7_draft.txt', 'You write drafts.')
    .put('step', 'draft_writer', { name: 'draft_writer', kind: 'llm', prompt: { file: 'prompts/7_draft.txt' } })
    .put('flow', 'special', { name: 'special', steps: [{ step: 'triage' }, { step: 'draft_writer' }], result_from: 'draft_writer' })
    .put('profile', 'special', { name: 'special', flow: 'special', models: 'claude_mixed', token_sha256: 'abc', overrides: { draft_writer: { prompt_append: { file: 'prompts/7_draft.txt' } } } })
    .put('profile', 'other', { name: 'other', flow: 'special' })
    .put('model_set', 'claude_mixed', { name: 'claude_mixed' });
  gateway.dependents.set('prompt/prompts/7_draft.txt', ['step/draft_writer']);
  gateway.dependents.set('step/draft_writer', ['flow/special']);
  gateway.dependents.set('flow/special', ['profile/other', 'profile/special']);
  const logger = new FakeLogger();
  const create = new CreateTaggedDefinitionService(gateway, logger);
  const remove = new RemoveTaggedDefinitionService(gateway);
  return { gateway, logger, create, remove };
}

describe('rewriteReferences', () => {
  const renames = new Map([
    ['flow/special', 'special_v1-0'],
    ['step/draft_writer', 'draft_writer_v1-0'],
    ['prompt/prompts/7_draft.txt', 'prompts/7_draft_v1-0.txt'],
    ['model_set/claude_mixed', 'claude_mixed_v1-0'],
    ['mcp_server/dynamics_microservice', 'dynamics_microservice_v1-0'],
  ]);

  it('renames the definition and every reference to what was renamed, and nothing else', () => {
    const profile = {
      name: 'special',
      flow: 'special',
      models: 'claude_mixed',
      tools: { servers: ['dynamics_microservice', 'other'] },
      overrides: { draft_writer: { prompt_append: { file: 'prompts/7_draft.txt' } }, triage: { prompt_replace: { file: 'prompts/1.txt' } } },
      flows: { special: { models: 'claude_mixed' } },
      token_sha256: 'abc',
    };
    expect(rewriteReferences('profile', profile, 'special_v1-0', renames)).toEqual({
      name: 'special_v1-0',
      flow: 'special_v1-0',
      models: 'claude_mixed_v1-0',
      tools: { servers: ['dynamics_microservice_v1-0', 'other'] },
      overrides: { 'draft_writer_v1-0': { prompt_append: { file: 'prompts/7_draft_v1-0.txt' } }, triage: { prompt_replace: { file: 'prompts/1.txt' } } },
      flows: { 'special_v1-0': { models: 'claude_mixed_v1-0' } },
      token_sha256: 'abc',
    });
  });

  it('rewrites the steps of a flow and its result, and the prompt of a step', () => {
    expect(rewriteReferences('flow', { name: 'special', steps: [{ step: 'triage' }, { step: 'draft_writer', retry_on_status: true }], result_from: 'draft_writer' }, 'special_v1-0', renames)).toEqual({
      name: 'special_v1-0',
      steps: [{ step: 'triage' }, { step: 'draft_writer_v1-0', retry_on_status: true }],
      result_from: 'draft_writer_v1-0',
    });
    expect(rewriteReferences('step', { name: 'draft_writer', prompt: { file: 'prompts/7_draft.txt' }, answer: { pieces: [{ file: 'general/user_goal.json' }] } }, 'draft_writer_v1-0', renames)).toEqual({
      name: 'draft_writer_v1-0',
      prompt: { file: 'prompts/7_draft_v1-0.txt' },
      answer: { pieces: [{ file: 'general/user_goal.json' }] },
    });
  });

  it('does not change the content it was given, and leaves a prompt text alone', () => {
    const content = { name: 'a', flow: 'special' };
    rewriteReferences('profile', content, 'a_v1-0', renames);
    expect(content).toEqual({ name: 'a', flow: 'special' });
    expect(rewriteReferences('prompt', 'text', 'x', renames)).toBe('text');
  });
});

describe('proposeTag', () => {
  it('proposes v1-0 first, then one minor above the highest that exists', () => {
    expect(proposeTag('profile', 'special', ['special', 'chat'])).toBe('v1-0');
    expect(proposeTag('profile', 'special', ['special', 'special_v1_0', 'special_v1_3', 'special_v2_0', 'chat_v9_9'])).toBe('v2-1');
    expect(proposeTag('profile', 'special', ['special_v1_0', 'special_v1_10'])).toBe('v1-11');
    expect(proposeTag('flow', 'special', ['special_v1-0', 'special_v1-3'])).toBe('v1-4');
    expect(proposeTag('prompt', 'prompts/7_draft.txt', ['prompts/7_draft_v1-0.txt'])).toBe('v1-1');
  });
});

describe('CreateTaggedDefinition', () => {
  it('copies one definition as <name>_<tag> and leaves the original untouched', async () => {
    const { gateway, create } = world();
    const original = gateway.store.get('default/profile/special');
    const result = await create.execute({ pack: 'default', kind: 'profile', name: 'special', tag: 'v1-0', withChain: false });
    expect(result.ok && result.value.created).toEqual([{ pack: 'default', kind: 'profile', name: 'special_v1_0', file: 'packs/default/profiles/special_v1_0.json' }]);
    expect(gateway.store.get('default/profile/special')).toBe(original);
    expect(gateway.store.get('default/profile/special_v1_0')).toMatchObject({ name: 'special_v1_0', flow: 'special', token_sha256: 'abc' });
    expect(gateway.log).toEqual(['create profile/special_v1_0']);
  });

  it('makes the chain in dependency order, each pointing at the new names', async () => {
    const { gateway, create } = world();
    const result = await create.execute({ pack: 'default', kind: 'step', name: 'draft_writer', tag: 'v1-0', withChain: true });
    expect(result.ok && result.value.created.map((entry) => `${entry.kind}/${entry.name}`)).toEqual([
      'step/draft_writer_v1-0',
      'flow/special_v1-0',
      'profile/other_v1_0',
      'profile/special_v1_0',
    ]);
    expect(gateway.store.get('default/flow/special_v1-0')).toMatchObject({ steps: [{ step: 'triage' }, { step: 'draft_writer_v1-0' }], result_from: 'draft_writer_v1-0' });
    expect(gateway.store.get('default/profile/special_v1_0')).toMatchObject({ flow: 'special_v1-0', models: 'claude_mixed', overrides: { 'draft_writer_v1-0': {} } });
    expect(gateway.store.get('default/profile/other_v1_0')).toMatchObject({ flow: 'special_v1-0' });
    expect(gateway.store.get('default/flow/special')).toMatchObject({ steps: [{ step: 'triage' }, { step: 'draft_writer' }] });
  });

  it('starts a chain from a prompt: the prompt file, the step, the flow and the profiles', async () => {
    const { gateway, create } = world();
    const result = await create.execute({ pack: 'default', kind: 'prompt', name: 'prompts/7_draft.txt', tag: 'v1-0', withChain: true });
    expect(result.ok && result.value.created.map((entry) => entry.name)).toEqual(['prompts/7_draft_v1-0.txt', 'draft_writer_v1-0', 'special_v1-0', 'other_v1_0', 'special_v1_0']);
    expect(gateway.store.get('default/prompt/prompts/7_draft_v1-0.txt')).toBe('You write drafts.');
    expect(gateway.store.get('default/step/draft_writer_v1-0')).toMatchObject({ prompt: { file: 'prompts/7_draft_v1-0.txt' } });
  });

  it('refuses a name that exists, writes nothing and removes nothing', async () => {
    const { gateway, create } = world();
    gateway.put('profile', 'special_v1_0', { name: 'special_v1_0', about: 'mine' });
    const result = await create.execute({ pack: 'default', kind: 'profile', name: 'special', tag: 'v1-0', withChain: false });
    expect(!result.ok && result.error).toEqual({ code: ErrCreateFailed.code, cause: ErrDefinitionExists });
    expect(gateway.store.get('default/profile/special_v1_0')).toEqual({ name: 'special_v1_0', about: 'mine' });
    expect(gateway.log).toEqual(['create profile/special_v1_0']);
  });

  it('rolls back what the chain already created when one definition is refused, and says which', async () => {
    const { gateway, create } = world();
    gateway.refuseCreate.set('profile/special_v1_0', ErrAgentRejected);
    const before = [...gateway.store.keys()].sort();
    const result = await create.execute({ pack: 'default', kind: 'step', name: 'draft_writer', tag: 'v1-0', withChain: true });
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.error.code).toBe(ErrChainRolledBack.code);
    const failure = result.error.cause as ChainFailureOutboundDTO;
    expect(failure).toMatchObject({ refused: 'profile/special_v1_0', refusal: ErrAgentRejected, stuck: [] });
    expect(failure.rolledBack).toEqual(['profile/other_v1_0', 'flow/special_v1-0', 'step/draft_writer_v1-0']);
    expect([...gateway.store.keys()].sort()).toEqual(before);
  });

  it('reports what could not be removed again', async () => {
    const { gateway, create } = world();
    gateway.refuseCreate.set('profile/other_v1_0', ErrAgentRejected);
    gateway.refuseRemove.add('flow/special_v1-0');
    const result = await create.execute({ pack: 'default', kind: 'step', name: 'draft_writer', tag: 'v1-0', withChain: true });
    const failure = !result.ok ? (result.error.cause as ChainFailureOutboundDTO) : undefined;
    expect(failure).toMatchObject({ rolledBack: ['step/draft_writer_v1-0'], stuck: ['flow/special_v1-0'] });
    expect(gateway.store.has('default/flow/special_v1-0')).toBe(true);
  });

  it('creates the definition itself from the content the form edited, and the rest of the chain from what is stored', async () => {
    const { gateway, create } = world();
    const result = await create.execute({ pack: 'default', kind: 'step', name: 'draft_writer', tag: 'v1-0', withChain: true, content: { name: 'draft_writer', kind: 'code', prompt: { file: 'prompts/7_draft.txt' } } });
    expect(result.ok).toBe(true);
    expect(gateway.store.get('default/step/draft_writer_v1-0')).toEqual({ name: 'draft_writer_v1-0', kind: 'code', prompt: { file: 'prompts/7_draft.txt' } });
    expect(gateway.store.get('default/flow/special_v1-0')).toMatchObject({ steps: [{ step: 'triage' }, { step: 'draft_writer_v1-0' }] });
  });

  it('refuses a read-only kind, a bad tag and a bad name before any call', async () => {
    const { gateway, create } = world();
    const readOnly = await create.execute({ pack: 'default', kind: 'price_list', name: 'gemini_models', tag: 'v1-0', withChain: false });
    const dotted = await create.execute({ pack: 'default', kind: 'profile', name: 'special', tag: 'v1.0', withChain: false });
    const path = await create.execute({ pack: 'default', kind: 'profile', name: '../special', tag: 'v1-0', withChain: false });
    expect(!readOnly.ok && readOnly.error).toBe(ErrKindReadOnly);
    expect(!dotted.ok && dotted.error).toBe(ErrTagInvalid);
    expect(path.ok).toBe(false);
    expect(gateway.log).toEqual([]);
  });

  it('logs only codes and counts', async () => {
    const { logger, create } = world();
    await create.execute({ pack: 'default', kind: 'profile', name: 'special', tag: 'v1-0', withChain: false });
    expect(JSON.stringify(logger.lines)).not.toContain('token_sha256');
    expect(JSON.stringify(logger.lines)).not.toContain('claude_mixed');
  });
});

describe('RemoveTaggedDefinition', () => {
  it('removes a version made on the page and refuses an original before any call', async () => {
    const { gateway, create, remove } = world();
    await create.execute({ pack: 'default', kind: 'profile', name: 'special', tag: 'v1-0', withChain: false });
    gateway.log.length = 0;
    const original = await remove.execute({ pack: 'default', kind: 'profile', name: 'special' });
    expect(!original.ok && original.error).toBe(ErrNotTagged);
    expect(gateway.log).toEqual([]);
    const removed = await remove.execute({ pack: 'default', kind: 'profile', name: 'special_v1_0' });
    expect(removed.ok).toBe(true);
    expect(gateway.store.has('default/profile/special_v1_0')).toBe(false);
  });

  it('refuses a read-only kind and wraps a refusal of the service', async () => {
    const { gateway, remove } = world();
    const readOnly = await remove.execute({ pack: 'default', kind: 'state_fields', name: 'state_fields_v1-0' });
    expect(!readOnly.ok && readOnly.error).toBe(ErrKindReadOnly);
    gateway.put('flow', 'special_v1-0', {});
    gateway.refuseRemove.add('flow/special_v1-0');
    const refused = await remove.execute({ pack: 'default', kind: 'flow', name: 'special_v1-0' });
    expect(!refused.ok && refused.error.code).toBe(ErrRemoveFailed.code);
  });
});

describe('DefinitionFormScreenService', () => {
  function form() {
    const { gateway, create, remove } = world();
    const screen = new DefinitionFormScreenService(new ReadDefinitionService(gateway), new ListDependentsService(gateway), create, remove, new ListDefinitionNamesService(gateway));
    return { gateway, screen };
  }

  it('opens a definition, shows what uses it and proposes the next free tag', async () => {
    const { gateway, screen } = form();
    gateway.put('profile', 'special_v1_0', {});
    const seen: string[] = [];
    screen.subscribe(() => seen.push(screen.getState().status));
    await screen.open('default', 'flow', 'special');
    expect(seen).toEqual(['loading', 'ready']);
    expect(screen.getState()).toMatchObject({ kind: 'flow', name: 'special', tag: 'v1-0', dependents: ['profile/other', 'profile/special'], status: 'ready', original: { name: 'special' } });
    await screen.open('default', 'profile', 'special');
    expect(screen.getState().tag).toBe('v1-1');
  });

  it('checks the tag as it is typed and refuses to save a bad one', async () => {
    const { gateway, screen } = form();
    await screen.open('default', 'profile', 'special');
    screen.setTag('v1.0');
    expect(screen.getState().tagErrorCode).toBe(ErrTagInvalid.code);
    await screen.save();
    expect(gateway.log).toEqual([]);
    screen.setTag('v3-4');
    expect(screen.getState().tagErrorCode).toBeUndefined();
  });

  it('saves, goes saving then saved, and lists the files written', async () => {
    const { gateway, screen } = form();
    await screen.open('default', 'step', 'draft_writer');
    screen.setWithChain(true);
    const seen: string[] = [];
    screen.subscribe(() => seen.push(screen.getState().status));
    await screen.save();
    expect(seen).toEqual(['saving', 'saved']);
    expect(screen.getState().created.map((entry) => entry.file)).toEqual([
      'packs/default/step_defs/draft_writer_v1-0.json',
      'packs/default/flows/special_v1-0.json',
      'packs/default/profiles/other_v1_0.json',
      'packs/default/profiles/special_v1_0.json',
    ]);
    expect(gateway.store.has('default/flow/special_v1-0')).toBe(true);
  });

  it('shows a refusal with what was rolled back', async () => {
    const { gateway, screen } = form();
    gateway.refuseCreate.set('profile/special_v1_0', ErrAgentRejected);
    await screen.open('default', 'step', 'draft_writer');
    screen.setWithChain(true);
    await screen.save();
    expect(screen.getState()).toMatchObject({ status: 'failed', errorCode: ErrAgentRejected.code, rolledBack: ['profile/other_v1_0', 'flow/special_v1-0', 'step/draft_writer_v1-0'] });
  });

  it('says unavailable, not failed, when the admin switch is off', async () => {
    const { gateway, screen } = form();
    gateway.switchOff = true;
    await screen.open('default', 'profile', 'special');
    expect(screen.getState().status).toBe('unavailable');
  });

  it('refuses to open a read-only kind and removes only a tagged version', async () => {
    const { gateway, screen } = form();
    await screen.open('default', 'price_list', 'gemini_models');
    expect(screen.getState()).toMatchObject({ status: 'failed' });
    gateway.put('profile', 'special_v1_0', {});
    await screen.remove('default', 'profile', 'special');
    expect(screen.getState().errorCode).toBe(ErrNotTagged.code);
    await screen.remove('default', 'profile', 'special_v1_0');
    expect(screen.getState().status).toBe('ready');
    expect(gateway.store.has('default/profile/special_v1_0')).toBe(false);
  });

  it('keeps the unused switch export referenced', () => {
    expect(ErrSwitchOff.code).toBe('SwitchOff');
  });
});
