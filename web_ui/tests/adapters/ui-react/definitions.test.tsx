import '../../support/dom-environment';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { ErrAgentRejected } from '@/application/errors/shared';
import type { ReadViewPort } from '@/application/public/dashboard';
import { ok } from '@/domain/base/result';
import { CreateTaggedDefinitionService } from '@/application/services/definitions/create-tagged-definition.service';
import { DefinitionFormScreenService } from '@/application/services/definitions/definition-form-screen.service';
import { ListDefinitionNamesService } from '@/application/services/definitions/list-definition-names.service';
import { ListDependentsService } from '@/application/services/definitions/list-dependents.service';
import { ReadDefinitionService } from '@/application/services/definitions/read-definition.service';
import { RemoveTaggedDefinitionService } from '@/application/services/definitions/remove-tagged-definition.service';
import { DefinitionsPanel } from '@/infrastructure/inbound/ui-react/dashboard/definitions/definitions-panel';
import { getAt, listOf, setAt } from '@/infrastructure/inbound/ui-react/dashboard/definitions/definition-fields';
import { FakeDefinitionsGateway, FakeLogger } from '../../fakes/ports';

afterEach(cleanup);

function gatewayWithDefinitions() {
  const gateway = new FakeDefinitionsGateway();
  gateway
    .put('profile', 'chat', { schema_version: 1, name: 'chat', about: 'A plain reply', token_sha256: 'abc', flow: 'conversation', models: 'claude_haiku', tools: { servers: [] }, inputs: { requires: ['user_goal'], accepts: [] }, tested: '2026-11-26' })
    .put('profile', 'special', { schema_version: 1, name: 'special', flow: 'special', models: 'claude_mixed' })
    .put('flow', 'conversation', { schema_version: 1, name: 'conversation', about: 'A reply', steps: [{ step: 'draft_writer' }, { step: 'editor', retry_on_status: true }], result_from: 'editor' })
    .put('step', 'draft_writer', { schema_version: 1, name: 'draft_writer', about: 'Writes the draft', kind: 'llm', prompt: { file: 'prompts/7.txt' }, default_models: ['model-1'], group: 'common' })
    .put('model_set', 'claude_mixed', { schema_version: 1, name: 'claude_mixed', _about: 'Mixed', default: ['haiku'], project_manager: ['sonnet'] })
    .put('mcp_server', 'dynamics', { dynamics: { type: 'streamable_http', url: '${DYNAMICS_MCP_URL}', job_protocol: 'dynamics_v1', allowed_tools: ['customer_orders', 'order_status'] } })
    .put('prompt', 'prompts/7.txt', 'You write drafts.')
    .put('state_fields', 'state_fields', { fields: ['a'] })
    .put('price_list', 'gemini_models', { models: {} });
  gateway.dependents.set('flow/conversation', ['profile/chat']);
  gateway.dependents.set('step/draft_writer', ['flow/conversation']);
  gateway.dependents.set('prompt/prompts/7.txt', ['step/draft_writer']);
  return gateway;
}

/** packsView answers the Dashboard's profiles view the way a service on packs does: every entry carries its pack. */
const packsView: ReadViewPort = {
  execute: async () =>
    ok({
      view: 'profiles',
      content: [
        { name: 'default-chat', pack: 'default', local_name: 'chat' },
        { name: 'dynamics-special', pack: 'dynamics', local_name: 'special' },
        { name: 'default-default', pack: 'default', local_name: 'default' },
        { name: 'robot-gesture', pack: 'robot', local_name: 'gesture' },
      ] as never,
    }),
};

function mount(gateway = gatewayWithDefinitions()) {
  const logger = new FakeLogger();
  const names = new ListDefinitionNamesService(gateway);
  const read = new ReadDefinitionService(gateway);
  const form = new DefinitionFormScreenService(read, new ListDependentsService(gateway), new CreateTaggedDefinitionService(gateway, logger), new RemoveTaggedDefinitionService(gateway), names);
  render(<DefinitionsPanel form={form} names={names} read={read} packs={packsView} />);
  return { gateway, form };
}

async function pickKind(kind: string) {
  await act(async () => {
    fireEvent.change(screen.getByLabelText('Kind'), { target: { value: kind } });
  });
}

async function openForm(kind: string, name: string) {
  await pickKind(kind);
  const row = await screen.findByTestId(`definition-${name}`);
  await act(async () => {
    fireEvent.click(within(row).getByRole('button', { name: 'New version' }));
  });
  return screen.findByTestId('definition-form');
}

async function change(label: string, value: string, scope: { getByLabelText: (text: string) => HTMLElement } = screen) {
  await act(async () => {
    fireEvent.change(scope.getByLabelText(label), { target: { value } });
  });
}

async function save() {
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Create the new version' }));
  });
}

describe('the list of definitions', () => {
  it('lists the definitions of a kind and offers a new version of each', async () => {
    mount();
    const row = await screen.findByTestId('definition-chat');
    expect(within(row).getByRole('button', { name: 'New version' })).toBeTruthy();
    expect(screen.getByTestId('definition-special')).toBeTruthy();
  });

  it('shows state_fields and price_list read-only: viewed, never edited', async () => {
    mount();
    await pickKind('state_fields');
    expect(await screen.findByText(/shown read-only/)).toBeTruthy();
    const row = await screen.findByTestId('definition-state_fields');
    expect(within(row).queryByRole('button', { name: 'New version' })).toBeNull();
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'View' }));
    });
    expect((await screen.findByTestId('definition-view')).textContent).toContain('"fields"');
    await pickKind('price_list');
    expect(screen.queryByRole('button', { name: 'New version' })).toBeNull();
  });
});

describe('the pack', () => {
  it('offers the packs the profiles view names, once each and sorted, and starts on default', async () => {
    mount();
    await waitFor(() => expect(Array.from((screen.getByLabelText('Pack') as HTMLSelectElement).options ?? []).map((option) => option.value)).toEqual(['default', 'dynamics', 'robot']));
    expect((screen.getByLabelText('Pack') as HTMLSelectElement).value).toBe('default');
  });

  it('lists the definitions of the pack that is chosen, and only those', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.put('profile', 'special', { name: 'special', flow: 'special' }, 'dynamics').put('profile', 'dynamics', { name: 'dynamics', flow: 'special' }, 'dynamics');
    mount(gateway);
    await screen.findByTestId('definition-chat');
    await waitFor(() => expect(Array.from((screen.getByLabelText('Pack') as HTMLSelectElement).options ?? [])).toHaveLength(3));
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Pack'), { target: { value: 'dynamics' } });
    });
    await waitFor(() => expect(screen.queryByTestId('definition-chat')).toBeNull());
    expect(screen.getByTestId('definition-dynamics')).toBeTruthy();
    expect(gateway.packsAsked.at(-1)).toBe('dynamics');
  });

  it('opens, saves and removes inside the pack that is chosen, never in another one', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.put('profile', 'special', { name: 'special', flow: 'special' }, 'dynamics');
    mount(gateway);
    await waitFor(() => expect(Array.from((screen.getByLabelText('Pack') as HTMLSelectElement).options ?? [])).toHaveLength(3));
    await act(async () => {
      fireEvent.change(screen.getByLabelText('Pack'), { target: { value: 'dynamics' } });
    });
    const form = await openForm('profile', 'special');
    expect(within(form).getByRole('heading').textContent).toContain('pack dynamics');
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.has('dynamics/profile/special_v1_0')).toBe(true);
    expect(gateway.store.has('default/profile/special_v1_0')).toBe(false);
    expect(screen.getByTestId('saved').textContent).toContain('packs/dynamics/profiles/special_v1_0.json');
    expect(new Set(gateway.packsAsked.slice(-4))).toEqual(new Set(['dynamics']));
  });

  it('is a typed name when the service lists no pack (the profiles view is off), and still addresses that pack', async () => {
    const gateway = gatewayWithDefinitions();
    const names = new ListDefinitionNamesService(gateway);
    const read = new ReadDefinitionService(gateway);
    const form = new DefinitionFormScreenService(read, new ListDependentsService(gateway), new CreateTaggedDefinitionService(gateway, new FakeLogger()), new RemoveTaggedDefinitionService(gateway), names);
    const nothing: ReadViewPort = { execute: async () => ok({ view: 'profiles', content: [] as never }) };
    render(<DefinitionsPanel form={form} names={names} read={read} packs={nothing} />);
    const box = (await screen.findByLabelText('Pack')) as HTMLInputElement;
    expect(box.tagName).toBe('INPUT');
    expect(box.value).toBe('default');
    await screen.findByTestId('definition-chat');
  });
});

describe('a new version', () => {
  it('starts from the stored content, proposes the next free tag and shows the name it will be saved as', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.put('profile', 'chat_v1_0', { name: 'chat_v1_0' }).put('profile', 'chat_v1_3', { name: 'chat_v1_3' });
    mount(gateway);
    const form = await openForm('profile', 'chat');
    expect((within(form).getByLabelText('About') as HTMLTextAreaElement).value).toBe('A plain reply');
    expect((within(form).getByLabelText('Flow') as HTMLInputElement).value).toBe('conversation');
    expect((within(form).getByLabelText('Tag') as HTMLInputElement).value).toBe('v1-4');
    expect(within(form).getByText('It will be saved as chat_v1_4')).toBeTruthy();
  });

  it('saves the edited content as <name>_<tag>, says the file the service wrote, and never touches the original', async () => {
    const { gateway } = mount();
    const original = gateway.store.get('default/profile/chat');
    const form = await openForm('profile', 'chat');
    await change('About', 'A changed reply', within(form));
    await change('Tag', 'v2-0', within(form));
    await save();
    const saved = await screen.findByTestId('saved');
    expect(saved.textContent).toContain('packs/default/profiles/chat_v2_0.json');
    expect(saved.textContent).toContain('nothing is committed');
    expect(gateway.store.get('default/profile/chat_v2_0')).toMatchObject({ name: 'chat_v2_0', about: 'A changed reply', flow: 'conversation', token_sha256: 'abc' });
    expect(gateway.store.get('default/profile/chat')).toBe(original);
    expect(gateway.log).toEqual(['create profile/chat_v2_0']);
    await waitFor(() => expect(screen.getByTestId('definition-chat_v2_0')).toBeTruthy());
  });

  it('keeps every field the form does not offer, exactly as it was', async () => {
    const { gateway } = mount();
    const form = await openForm('profile', 'chat');
    await change('Flow', 'other_flow', within(form));
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.get('default/profile/chat_v1_0')).toEqual({
      schema_version: 1,
      name: 'chat_v1_0',
      about: 'A plain reply',
      token_sha256: 'abc',
      flow: 'other_flow',
      models: 'claude_haiku',
      tools: { servers: [] },
      inputs: { requires: ['user_goal'], accepts: [] },
      tested: '2026-11-26',
    });
  });

  it('needs the tag to be typed: a tag with a dot is refused, with words, and nothing is created', async () => {
    const { gateway } = mount();
    const form = await openForm('profile', 'chat');
    await change('Tag', 'v1.0', within(form));
    expect(within(form).getByRole('alert').textContent).toContain('The tag must look like v1-0');
    expect(within(form).queryByText(/It will be saved as/)).toBeNull();
    await change('Tag', '', within(form));
    expect((screen.getByRole('button', { name: 'Create the new version' }) as HTMLButtonElement).disabled).toBe(true);
    await change('Tag', 'v1.0', within(form));
    await save();
    expect(gateway.log).toEqual([]);
  });

  it('says "already exists" and changes nothing when the name is taken', async () => {
    const { gateway } = mount();
    const form = await openForm('profile', 'chat');
    gateway.put('profile', 'chat_v1_0', { name: 'chat_v1_0', about: 'mine' });
    await change('Tag', 'v1-0', within(form));
    await save();
    const failure = await screen.findByTestId('failure');
    expect(failure.textContent).toContain('A definition with that name already exists. Nothing was changed.');
    expect(gateway.store.get('default/profile/chat_v1_0')).toEqual({ name: 'chat_v1_0', about: 'mine' });
  });

  it('shows the problems the service answered when it refuses the definition', async () => {
    const { gateway } = mount();
    gateway.refuseCreate.set('profile/chat_v1_0', { ...ErrAgentRejected, problems: ['flow `nothing` does not exist', 'models: unknown set'] });
    const form = await openForm('profile', 'chat');
    await change('Tag', 'v1-0', within(form));
    await save();
    const problems = await screen.findByTestId('problems');
    expect(Array.from(problems.querySelectorAll('li')).map((item) => item.textContent)).toEqual(['flow `nothing` does not exist', 'models: unknown set']);
    expect(gateway.store.has('default/profile/chat_v1_0')).toBe(false);
  });
});

describe('the chain', () => {
  it('lists what uses the definition, and with the checkbox creates the copies in dependency order, each pointing at the new names', async () => {
    const { gateway } = mount();
    const form = await openForm('step', 'draft_writer');
    expect(within(form).getByTestId('dependents').textContent).toContain('flow/conversation');
    await act(async () => {
      fireEvent.click(within(form).getByLabelText('Also create tagged copies of what uses it'));
    });
    await save();
    const saved = await screen.findByTestId('saved');
    expect(Array.from(saved.querySelectorAll('li')).map((item) => item.textContent)).toEqual(['packs/default/step_defs/draft_writer_v1-0.json', 'packs/default/flows/conversation_v1-0.json', 'packs/default/profiles/chat_v1_0.json']);
    expect(gateway.store.get('default/flow/conversation_v1-0')).toMatchObject({ steps: [{ step: 'draft_writer_v1-0' }, { step: 'editor', retry_on_status: true }] });
    expect(gateway.store.get('default/profile/chat_v1_0')).toMatchObject({ flow: 'conversation_v1-0' });
    expect(gateway.log).toEqual(['create step/draft_writer_v1-0', 'create flow/conversation_v1-0', 'create profile/chat_v1_0']);
  });

  it('without the checkbox makes the one definition only', async () => {
    const { gateway } = mount();
    await openForm('step', 'draft_writer');
    await save();
    await screen.findByTestId('saved');
    expect(gateway.log).toEqual(['create step/draft_writer_v1-0']);
  });

  it('removes the copies already made when one is refused, and shows what was removed and why', async () => {
    const { gateway } = mount();
    gateway.refuseCreate.set('profile/chat_v1_0', { ...ErrAgentRejected, problems: ['the profile is not valid'] });
    const form = await openForm('step', 'draft_writer');
    await act(async () => {
      fireEvent.click(within(form).getByLabelText('Also create tagged copies of what uses it'));
    });
    await save();
    const failure = await screen.findByTestId('failure');
    expect(within(failure).getByTestId('problems').textContent).toBe('the profile is not valid');
    expect(Array.from(within(failure).getByTestId('rolled-back').querySelectorAll('li')).map((item) => item.textContent)).toEqual(['flow/conversation_v1-0', 'step/draft_writer_v1-0']);
    expect(gateway.store.has('default/step/draft_writer_v1-0')).toBe(false);
    expect(gateway.store.has('default/flow/conversation_v1-0')).toBe(false);
  });
});

describe('opening another definition', () => {
  it('shows the fields of the one opened last, never the text of the one before', async () => {
    mount();
    const first = await openForm('profile', 'chat');
    expect((within(first).getByLabelText('Inputs it requires') as HTMLTextAreaElement).value).toBe('user_goal');
    const row = screen.getByTestId('definition-special');
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'New version' }));
    });
    await waitFor(() => expect(within(screen.getByTestId('definition-form')).getByLabelText('Flow')).toHaveProperty('value', 'special'));
    const second = screen.getByTestId('definition-form');
    expect((within(second).getByLabelText('Inputs it requires') as HTMLTextAreaElement).value).toBe('');
    expect(JSON.parse(within(second).getByTestId('draft-json').textContent ?? '{}')).not.toHaveProperty('inputs');
  });
});

describe('a form per kind', () => {
  it('flow: edits its steps as rows, adds one and removes one', async () => {
    const { gateway } = mount();
    const form = await openForm('flow', 'conversation');
    expect((within(form).getByLabelText('Step 1') as HTMLInputElement).value).toBe('draft_writer');
    expect((within(form).getByLabelText('retry on status 2') as HTMLInputElement).checked).toBe(true);
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Add a step' }));
    });
    await change('Step 3', 'safety_gate', within(form));
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Remove the step 1' }));
    });
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.get('default/flow/conversation_v1-0')).toMatchObject({ name: 'conversation_v1-0', steps: [{ step: 'editor', retry_on_status: true }, { step: 'safety_gate' }], result_from: 'editor' });
  });

  it('step: edits its kind, prompt file and default models', async () => {
    const { gateway } = mount();
    const form = await openForm('step', 'draft_writer');
    await change('Kind', 'code', within(form));
    await change('Prompt file', 'prompts/8.txt', within(form));
    await change('Default models (first answers)', 'model-2, model-3', within(form));
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.get('default/step/draft_writer_v1-0')).toMatchObject({ kind: 'code', prompt: { file: 'prompts/8.txt' }, default_models: ['model-2', 'model-3'], group: 'common' });
  });

  it('model set: edits the models of each row', async () => {
    const { gateway } = mount();
    const form = await openForm('model_set', 'claude_mixed');
    await change('Step or default project_manager', 'sonnet, opus', within(form));
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.get('default/model_set/claude_mixed_v1-0')).toMatchObject({ name: 'claude_mixed_v1-0', default: ['haiku'], project_manager: ['sonnet', 'opus'] });
  });

  it('MCP server: edits the fields inside the one key of its file, and the copy is keyed by its new name with no name field', async () => {
    const { gateway } = mount();
    const form = await openForm('mcp_server', 'dynamics');
    expect((within(form).getByLabelText('Address (an environment variable name in the file)') as HTMLInputElement).value).toBe('${DYNAMICS_MCP_URL}');
    await change('Allowed tools', 'customer_orders', within(form));
    await change('Tag', 'v1-0', within(form));
    await save();
    await screen.findByTestId('saved');
    expect(gateway.store.get('default/mcp_server/dynamics_v1-0')).toEqual({ 'dynamics_v1-0': { type: 'streamable_http', url: '${DYNAMICS_MCP_URL}', job_protocol: 'dynamics_v1', allowed_tools: ['customer_orders'] } });
  });

  it('prompt: edits the text, and the file name keeps its extension', async () => {
    const { gateway } = mount();
    const form = await openForm('prompt', 'prompts/7.txt');
    await change('Text of the prompt', 'You write better drafts.', within(form));
    await save();
    const saved = await screen.findByTestId('saved');
    expect(saved.textContent).toContain('prompts/7_v1-0.txt');
    expect(gateway.store.get('default/prompt/prompts/7_v1-0.txt')).toBe('You write better drafts.');
  });

  it('shows the whole content that will be saved', async () => {
    mount();
    const form = await openForm('profile', 'chat');
    await change('About', 'Edited', within(form));
    const shown = JSON.parse(within(form).getByTestId('draft-json').textContent ?? '{}');
    expect(shown).toMatchObject({ about: 'Edited', token_sha256: 'abc' });
  });
});

describe('removing a version', () => {
  it('is offered only for a name that ends in a tag, asks to confirm, and removes it', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.put('profile', 'chat_v1_0', { name: 'chat_v1_0' });
    mount(gateway);
    const original = await screen.findByTestId('definition-chat');
    expect(within(original).queryByRole('button', { name: 'Remove' })).toBeNull();
    const tagged = await screen.findByTestId('definition-chat_v1_0');
    expect(within(tagged).getByText('(made here)')).toBeTruthy();
    await act(async () => {
      fireEvent.click(within(tagged).getByRole('button', { name: 'Remove' }));
    });
    expect(gateway.log).toEqual([]);
    await act(async () => {
      fireEvent.click(within(tagged).getByRole('button', { name: 'Confirm: remove it' }));
    });
    await waitFor(() => expect(screen.queryByTestId('definition-chat_v1_0')).toBeNull());
    expect(gateway.log).toEqual(['remove profile/chat_v1_0']);
    expect(gateway.store.has('default/profile/chat')).toBe(true);
  });

  it('can be cancelled, and shows the refusal of the service when something still uses it', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.put('flow', 'conversation_v1-0', { name: 'conversation_v1-0' });
    gateway.refuseRemove.add('flow/conversation_v1-0');
    const { form } = mount(gateway);
    await pickKind('flow');
    const row = await screen.findByTestId('definition-conversation_v1-0');
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'Remove' }));
    });
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'Cancel' }));
    });
    expect(within(row).getByRole('button', { name: 'Remove' })).toBeTruthy();
    expect(gateway.log).toEqual([]);
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'Remove' }));
    });
    await act(async () => {
      fireEvent.click(within(row).getByRole('button', { name: 'Confirm: remove it' }));
    });
    expect(form.getState()).toMatchObject({ status: 'failed', errorCode: 'Refused' });
    expect(gateway.store.has('default/flow/conversation_v1-0')).toBe(true);
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Failed: Refused');
    expect(screen.queryByText(/Removed conversation_v1-0/)).toBeNull();
  });
});

describe('when the admin routes are off', () => {
  it('shows one line and no list of definitions', async () => {
    const gateway = gatewayWithDefinitions();
    gateway.switchOff = true;
    mount(gateway);
    const line = await screen.findByRole('status');
    expect(line.textContent).toBe('unavailable: switch AI_AGENT_INTERNAL_ADMIN is off: the forms are disabled');
    expect(screen.queryByRole('button', { name: 'New version' })).toBeNull();
  });

  it('disables the form when the service turns the admin routes off after it was opened', async () => {
    const { gateway } = mount();
    const form = await openForm('profile', 'chat');
    gateway.switchOff = true;
    await save();
    await waitFor(() => expect(within(form).getByRole('status').textContent).toContain('unavailable: switch AI_AGENT_INTERNAL_ADMIN is off'));
    expect((within(form).getByLabelText('About') as HTMLTextAreaElement).disabled).toBe(true);
    expect((screen.getByRole('button', { name: 'Create the new version' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('closes the form', async () => {
    mount();
    const form = await openForm('profile', 'chat');
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Close' }));
    });
    expect(screen.queryByTestId('definition-form')).toBeNull();
  });
});

describe('the helpers that read and write the content', () => {
  it('reads and writes a path without changing what it was given, and removes a key set to undefined', () => {
    const content = { a: { b: 1 }, keep: true };
    expect(getAt(content, ['a', 'b'])).toBe(1);
    expect(setAt(content, ['a', 'b'], 2)).toEqual({ a: { b: 2 }, keep: true });
    expect(setAt(content, ['a', 'c'], 'x')).toEqual({ a: { b: 1, c: 'x' }, keep: true });
    expect(setAt(content, ['a'], undefined)).toEqual({ keep: true });
    expect(content).toEqual({ a: { b: 1 }, keep: true });
    expect(setAt({ only: { url: 'x' } }, ['*', 'url'], 'y')).toEqual({ only: { url: 'y' } });
  });

  it('turns typed text into a list of names, and blank text into no list', () => {
    expect(listOf('a, b\n c ,,')).toEqual(['a', 'b', 'c']);
    expect(listOf('  \n ')).toBeUndefined();
  });
});

describe('the definition screens hold no logic of the core or the network', () => {
  const root = resolve(__dirname, '..', '..', '..', 'src', 'infrastructure', 'inbound', 'ui-react', 'dashboard', 'definitions');
  const filesOf = (dir: string): string[] => readdirSync(dir).flatMap((name) => (statSync(join(dir, name)).isDirectory() ? filesOf(join(dir, name)) : [join(dir, name)]));

  it('has no fetch, no router call, no environment variable and no regular expression of a rule', () => {
    for (const file of filesOf(root)) {
      const text = readFileSync(file, 'utf8');
      expect(text, file).not.toMatch(/\bfetch\(|useRouter|usePathname|process\.env|EventSource|localStorage|new RegExp|\.test\(/);
    }
  });
});
