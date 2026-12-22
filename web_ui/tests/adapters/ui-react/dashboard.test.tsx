import '../../support/dom-environment';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import type { AppError } from '@/domain/base/app-error';
import type { JsonValue } from '@/domain/base/json-value';
import { type Result, err, ok } from '@/domain/base/result';
import { ErrAgentUnreachable, ErrSwitchOff } from '@/application/errors/shared';
import { ErrReadViewFailed } from '@/application/errors/dashboard';
import { ViewScreenService } from '@/application/services/dashboard/view-screen.service';
import type { PreviewPromptPort, ReadSwitchStatusPort, ReadViewPort, SwitchStatusOutboundDTO, ViewOutboundDTO } from '@/application/public/dashboard';
import { AppShell } from '@/infrastructure/inbound/ui-react/shared/components/app-shell';
import { DashboardScreen, VIEW_TABS } from '@/infrastructure/inbound/ui-react/dashboard/screens/dashboard-screen';
import { recorded } from '../../fakes/fake-agent';

afterEach(cleanup);

const contentOf = (view: string): JsonValue => (recorded(`dashboard-${view}`).json as { data: { content: JsonValue } }).data.content;

/** RecordedViews is a ReadViewPort that answers with the recorded content of each view of the real service. */
class RecordedViews implements ReadViewPort {
  readonly asked: string[] = [];
  override: ((view: string) => Result<ViewOutboundDTO, AppError> | undefined) | undefined;
  async execute(input: { view: string; name?: string }): Promise<Result<ViewOutboundDTO, AppError>> {
    this.asked.push(input.view);
    return this.override?.(input.view) ?? ok({ view: input.view, content: contentOf(input.view) });
  }
}

const switchesOf = (status: SwitchStatusOutboundDTO | 'down'): ReadSwitchStatusPort => ({
  execute: async () => (status === 'down' ? err(ErrAgentUnreachable) : ok(status)),
});

const noPreview: PreviewPromptPort = { execute: async () => err(ErrAgentUnreachable) };
const allOn: SwitchStatusOutboundDTO = {
  agentBaseUrl: 'http://127.0.0.1:7998',
  healthy: true,
  groups: [
    { group: 'dashboard', on: true },
    { group: 'traces', on: true },
    { group: 'admin', on: false },
    { group: 'docs', on: false },
  ],
};

function mount(views = new RecordedViews(), preview: PreviewPromptPort = noPreview, switches: ReadSwitchStatusPort = switchesOf(allOn)) {
  const controller = new ViewScreenService(views);
  render(<DashboardScreen view={controller} preview={preview} switches={switches} />);
  return { controller, views };
}

async function open(tab: string) {
  await act(async () => {
    fireEvent.click(screen.getByRole('tab', { name: tab }));
  });
}

describe('the Dashboard', () => {
  it('has one tab per view of the closed list and starts on the sessions', async () => {
    const { views } = mount();
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual(['Sessions', 'Profiles', 'Flows', 'Steps', 'Models', 'Prompts', 'Schemas', 'MCP', 'Configuration', 'Usage']);
    expect(VIEW_TABS).toHaveLength(10);
    await screen.findByTestId('view-sessions');
    expect(views.asked).toEqual(['sessions']);
    expect(screen.getByRole('tab', { name: 'Sessions' }).getAttribute('aria-selected')).toBe('true');
  });

  it.each([
    ['Sessions', 'sessions', 'session-1'],
    ['Profiles', 'profiles', 'default-chat'],
    ['Flows', 'flows', 'default/conversation'],
    ['Steps', 'steps', 'default/triage_specialist'],
    ['Models', 'models', 'claude-haiku-4-5'],
    ['Prompts', 'prompts', 'prompts/7_drawf_writter.txt'],
    ['Schemas', 'schemas', 'draft_writer'],
    ['MCP', 'mcp', 'dynamics_microservice'],
    ['Configuration', 'configuration', 'fingerprint'],
    ['Usage', 'usage', 'total'],
  ])('shows the %s view with the rows of the real service', async (tab, view, text) => {
    mount();
    await open(tab);
    const panel = await screen.findByTestId(`view-${view}`);
    expect(within(panel).getAllByText(text, { exact: false }).length).toBeGreaterThan(0);
    expect(panel.querySelectorAll('tbody tr').length).toBeGreaterThan(0);
  });

  it('shows the host name of an MCP server and never a path or a key', async () => {
    mount();
    await open('MCP');
    const panel = await screen.findByTestId('view-mcp');
    expect(within(panel).getAllByText('placeholder.invalid').length).toBeGreaterThan(0);
    expect(panel.textContent).not.toMatch(/https?:\/\//);
  });

  it('keeps every table collapsible and starts with them open, so nothing is hidden', async () => {
    mount();
    await open('Models');
    const panel = await screen.findByTestId('view-models');
    const sections = Array.from(panel.querySelectorAll('details')).filter((section) => section.querySelector(':scope > summary') !== null && !section.closest('td'));
    expect(sections.length).toBe(12);
    expect(sections.every((section) => section.hasAttribute('open'))).toBe(true);
    expect(sections[0].querySelector('summary')?.textContent).toMatch(/Models per profile and step.*\d+ rows/);
  });

  it('shows the views that are one per pack as one group of tables under the name of each pack, sorted', async () => {
    mount();
    await open('Models');
    const panel = await screen.findByTestId('view-models');
    const groups = Array.from(panel.querySelectorAll('[data-testid^="pack-"]'));
    expect(groups.map((group) => group.getAttribute('data-testid'))).toEqual(['pack-default', 'pack-dynamics', 'pack-robot']);
    expect(within(groups[1] as HTMLElement).getByRole('heading', { name: 'Pack dynamics' })).toBeTruthy();
    expect(within(groups[1] as HTMLElement).getAllByText('claude_mixed', { exact: false }).length).toBeGreaterThan(0);
    expect(within(groups[2] as HTMLElement).queryByText('claude_mixed', { exact: false })).toBeNull();
    expect(within(groups[0] as HTMLElement).getByTestId('table-default-models-by-step')).toBeTruthy();
    for (const [tab, view] of [['Prompts', 'prompts'], ['Schemas', 'schemas']] as const) {
      await open(tab);
      const other = await screen.findByTestId(`view-${view}`);
      expect(Array.from(other.querySelectorAll('[data-testid^="pack-"]')).map((group) => group.getAttribute('data-testid'))).toEqual(['pack-default', 'pack-dynamics', 'pack-robot']);
    }
  });

  it('shows the MCP view of a service that answers one per pack, and the flat one it answers today, both', async () => {
    const flat = contentOf('mcp');
    const views = new RecordedViews();
    views.override = (view) => (view === 'mcp' ? ok({ view, content: { by_pack: { dynamics: flat, default: { servers: [], left_out: [], profiles: [] } } } as never }) : undefined);
    mount(views);
    await open('MCP');
    const panel = await screen.findByTestId('view-mcp');
    expect(Array.from(panel.querySelectorAll('[data-testid^="pack-"]')).map((group) => group.getAttribute('data-testid'))).toEqual(['pack-default', 'pack-dynamics']);
    expect(within(within(panel).getByTestId('pack-dynamics')).getAllByText('dynamics_microservice').length).toBeGreaterThan(0);
    cleanup();
    mount();
    await open('MCP');
    const plain = await screen.findByTestId('view-mcp');
    expect(plain.querySelectorAll('[data-testid^="pack-"]').length).toBe(0);
    expect(within(plain).getAllByText('dynamics_microservice').length).toBeGreaterThan(0);
  });

  it('shows the packs of the configuration and the public names of the profiles that run', async () => {
    mount();
    await open('Configuration');
    const panel = await screen.findByTestId('view-configuration');
    expect(within(panel).getByText('packs')).toBeTruthy();
    expect(within(panel).getByText('default-chat, default-default, default-identification', { exact: false })).toBeTruthy();
  });

  it.each([
    ['Profiles', 'profiles', 'table-profiles', 'robot-gesture', 'default-chat'],
    ['Flows', 'flows', 'table-flows', 'robot/movement', 'default/conversation'],
    ['Steps', 'steps', 'table-steps', 'robot/motion_planner', 'default/triage_specialist'],
  ])('has a pack column and a pack filter in the %s view: the packs found and "all packs"', async (tab, view, tableId, robotRow, defaultRow) => {
    mount();
    await open(tab);
    const panel = await screen.findByTestId(`view-${view}`);
    const table = within(panel).getByTestId(tableId);
    expect(within(table).getByRole('columnheader', { name: 'Pack' })).toBeTruthy();
    const filter = within(panel).getByLabelText('Pack') as HTMLSelectElement;
    expect(Array.from(filter.options).map((option) => option.textContent)).toEqual(['all packs', 'default', 'dynamics', 'robot']);
    const rowsOf = () => Array.from(within(panel).getByTestId(tableId).querySelectorAll('tbody tr')).filter((row) => row.querySelector('td') !== null);
    const all = rowsOf().length;
    expect(within(panel).getAllByText(defaultRow).length).toBeGreaterThan(0);
    await act(async () => {
      fireEvent.change(filter, { target: { value: 'robot' } });
    });
    expect(within(panel).getAllByText(robotRow).length).toBeGreaterThan(0);
    expect(within(panel).queryByText(defaultRow)).toBeNull();
    expect(rowsOf().length).toBeLessThan(all);
    expect(rowsOf().every((row) => row.textContent?.includes('robot'))).toBe(true);
    await act(async () => {
      fireEvent.change(filter, { target: { value: '' } });
    });
    expect(rowsOf().length).toBe(all);
  });

  it('has no pack filter in a view that has no pack column, and forgets a filter whose pack is gone', async () => {
    const views = new RecordedViews();
    mount(views);
    await open('Usage');
    expect(within(await screen.findByTestId('view-usage')).queryByLabelText('Pack')).toBeNull();
    await open('Profiles');
    const panel = await screen.findByTestId('view-profiles');
    await act(async () => {
      fireEvent.change(within(panel).getByLabelText('Pack'), { target: { value: 'robot' } });
    });
    views.override = (view) => (view === 'profiles' ? ok({ view, content: (contentOf('profiles') as { pack: string }[]).filter((entry) => entry.pack === 'default') as never }) : undefined);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Refresh' }));
    });
    await waitFor(() => expect(Array.from((within(screen.getByTestId('view-profiles')).getByLabelText('Pack') as HTMLSelectElement).options).map((option) => option.textContent)).toEqual(['all packs', 'default']));
    expect(within(screen.getByTestId('view-profiles')).getAllByText('default-chat').length).toBeGreaterThan(0);
  });

  it('still shows a service that has no packs: no pack column value, no filter', async () => {
    const views = new RecordedViews();
    views.override = (view) => (view === 'profiles' ? ok({ view, content: [{ name: 'chat', enabled: true, flow: 'conversation', needs_token: true, profile_hash: 'abcdef0123456789' }] as never }) : view === 'models' ? ok({ view, content: contentOf('models') && (Object.values((contentOf('models') as { by_pack: Record<string, JsonValue> }).by_pack)[0] as never) }) : undefined);
    mount(views);
    await open('Profiles');
    const panel = await screen.findByTestId('view-profiles');
    expect(within(panel).getAllByText('chat').length).toBeGreaterThan(0);
    expect(within(panel).queryByLabelText('Pack')).toBeNull();
    await open('Models');
    const models = await screen.findByTestId('view-models');
    expect(models.querySelectorAll('[data-testid^="pack-"]').length).toBe(0);
    expect(within(models).getAllByText('claude-haiku-4-5', { exact: false }).length).toBeGreaterThan(0);
  });

  it('gives each row its full detail, as the service sent it', async () => {
    mount();
    await screen.findByTestId('view-sessions');
    const detail = screen.getAllByText('Detail')[0].closest('details') as HTMLElement;
    expect(within(detail).getByText(/"session_id": "session-1"/)).toBeTruthy();
    expect(within(detail).getByText(/"total_tokens": 75/)).toBeTruthy();
  });

  it('links a session to its messages in Testing, carrying the session', async () => {
    mount();
    await screen.findByTestId('view-sessions');
    const link = screen.getByRole('link', { name: 'session-1' });
    expect(link.getAttribute('href')).toBe('/testing?session=session-1');
  });

  it('shows the empty state of a table with no rows, and the count of rows in its title', async () => {
    const views = new RecordedViews();
    views.override = (view) => (view === 'sessions' ? ok({ view, content: [] }) : undefined);
    mount(views);
    const panel = await screen.findByTestId('view-sessions');
    expect(within(panel).getByText('Nothing to show.')).toBeTruthy();
    expect(within(panel).getByText('0 rows')).toBeTruthy();
  });

  it('shows a content it has no layout for as one row with its whole content in the detail', async () => {
    const views = new RecordedViews();
    views.override = (view) => (view === 'sessions' ? ok({ view, content: { surprise: [1, 2, 3] } }) : undefined);
    mount(views);
    const panel = await screen.findByTestId('view-sessions');
    expect(panel.textContent).toContain('"surprise"');
  });

  it('shows a failure as words chosen from its code, not as a message of the service', async () => {
    const views = new RecordedViews();
    views.override = () => err({ code: ErrReadViewFailed.code, cause: ErrAgentUnreachable });
    mount(views);
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('The service does not answer');
    expect(alert.textContent).toContain('AgentUnreachable');
  });

  it('shows one line, "unavailable: switch X is off", when the switch of the views is off, and no table', async () => {
    const views = new RecordedViews();
    views.override = () => err({ code: ErrReadViewFailed.code, cause: ErrSwitchOff });
    mount(views);
    const line = await screen.findByRole('status');
    expect(line.textContent).toBe('unavailable: switch AI_AGENT_INTERNAL_DASHBOARD is off');
    expect(screen.queryByRole('alert')).toBeNull();
    expect(document.querySelector('table')).toBeNull();
  });

  it('refreshes the view that is shown', async () => {
    const { views } = mount();
    await screen.findByTestId('view-sessions');
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Refresh' }));
    });
    expect(views.asked).toEqual(['sessions', 'sessions']);
  });

  it('shows a pager only where there are more rows than one page', async () => {
    const views = new RecordedViews();
    const row = (n: number) => ({ session_id: `session_${n}`, profiles: [] });
    const profile = (n: number) => ({ name: `profile_${n}`, enabled: true, flow: 'special', needs_token: false, profile_hash: 'abcdef0123456789' });
    views.override = (view) => {
      if (view === 'sessions') return ok({ view, content: Array.from({ length: 45 }, (_, n) => row(n)) });
      if (view === 'profiles') return ok({ view, content: Array.from({ length: 20 }, (_, n) => profile(n)) });
      return undefined;
    };
    mount(views);
    const panel = await screen.findByTestId('view-sessions');
    expect(within(panel).getByText('Page 1 of 3')).toBeTruthy();
    expect(panel.querySelectorAll('tbody tr')).toHaveLength(20);
    fireEvent.click(within(panel).getByRole('button', { name: 'Next' }));
    expect(within(panel).getByText('Page 2 of 3')).toBeTruthy();
    expect(within(panel).getByRole('link', { name: 'session_20' })).toBeTruthy();
    fireEvent.click(within(panel).getByRole('button', { name: 'Next' }));
    expect(panel.querySelectorAll('tbody tr')).toHaveLength(5);
    expect((within(panel).getByRole('button', { name: 'Next' }) as HTMLButtonElement).disabled).toBe(true);

    fireEvent.click(within(panel).getByRole('button', { name: 'Previous' }));
    expect(within(panel).getByText('Page 2 of 3')).toBeTruthy();
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Refresh' }));
    });
    await waitFor(() => expect(within(screen.getByTestId('view-sessions')).getByText('Page 1 of 3')).toBeTruthy());

    await open('Profiles');
    const profiles = await screen.findByTestId('view-profiles');
    expect(within(profiles).queryByText(/Page \d+ of/)).toBeNull();
    expect(within(profiles).queryByRole('button', { name: 'Next' })).toBeNull();
  });

  it('shows where the service is and which groups exist, or that it does not answer', async () => {
    mount();
    expect(await screen.findByText('agent http://127.0.0.1:7998 · switches: dashboard ✔ traces ✔ admin ✖ docs ✖')).toBeTruthy();
    cleanup();
    mount(new RecordedViews(), noPreview, switchesOf('down'));
    expect(await screen.findByText('the service does not answer')).toBeTruthy();
  });
});

describe('the prompt preview', () => {
  const previewOf = (calls: { profile: string; step: string }[]): PreviewPromptPort => ({
    execute: async (input) => {
      calls.push(input);
      return ok({ prompt: `SYSTEM PROMPT of ${input.profile}/${input.step}`, promptFile: 'prompts/7.txt', changedByProfile: true });
    },
  });

  it('is on the Prompts tab only, asks for a profile and a step and shows the final prompt with its file', async () => {
    const calls: { profile: string; step: string }[] = [];
    mount(new RecordedViews(), previewOf(calls));
    await screen.findByTestId('view-sessions');
    expect(screen.queryByRole('region', { name: 'Prompt preview' })).toBeNull();
    await open('Prompts');
    const form = await screen.findByRole('region', { name: 'Prompt preview' });
    fireEvent.change(within(form).getByLabelText('Profile'), { target: { value: 'chat' } });
    fireEvent.change(within(form).getByLabelText('Step'), { target: { value: 'draft_writer' } });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Show the prompt' }));
    });
    await waitFor(() => expect(screen.getByTestId('prompt-preview').textContent).toBe('SYSTEM PROMPT of chat/draft_writer'));
    expect(calls).toEqual([{ profile: 'chat', step: 'draft_writer' }]);
    expect(form.textContent).toContain('prompts/7.txt');
    expect(form.textContent).toContain('Changed by the profile: yes');
  });

  it('shows a refusal with words from its code, and no stale prompt after it', async () => {
    let fail = false;
    const preview: PreviewPromptPort = {
      execute: async () => (fail ? err({ code: 'PreviewPromptFailed', cause: { code: 'SwitchOff' } }) : ok({ prompt: 'first', promptFile: undefined, changedByProfile: false })),
    };
    mount(new RecordedViews(), preview);
    await open('Prompts');
    const form = await screen.findByRole('region', { name: 'Prompt preview' });
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Show the prompt' }));
    });
    await waitFor(() => expect(screen.getByTestId('prompt-preview').textContent).toBe('first'));
    fail = true;
    await act(async () => {
      fireEvent.click(within(form).getByRole('button', { name: 'Show the prompt' }));
    });
    await waitFor(() => expect(within(form).getByRole('alert').textContent).toContain('its switch is off'));
    expect(screen.queryByTestId('prompt-preview')).toBeNull();
  });
});

describe('the screens hold no logic of the core or the network', () => {
  const root = resolve(__dirname, '..', '..', '..', 'src', 'infrastructure', 'inbound', 'ui-react');
  const filesOf = (dir: string): string[] => readdirSync(dir).flatMap((name) => (statSync(join(dir, name)).isDirectory() ? filesOf(join(dir, name)) : [join(dir, name)]));
  const files = [...filesOf(join(root, 'dashboard')), ...filesOf(join(root, 'shared', 'components', 'data-table'))];

  it('has no fetch, no router call, no environment variable, no stream and no rule of a value', () => {
    expect(files.length).toBeGreaterThan(8);
    for (const file of files) {
      const text = readFileSync(file, 'utf8');
      expect(text, file).not.toMatch(/\bfetch\(|useRouter|usePathname|router\.(push|replace)|process\.env|EventSource|new RegExp/);
    }
  });
});

// The shell is tested in this file so the jsdom environment, which is slow to load on a slow disk, is loaded once.
describe('the shell', () => {
  it('has the two menus, no login, and mounts the screen of the page', () => {
    render(
      <AppShell>
        <p>The page of the menu.</p>
      </AppShell>,
    );
    const navigation = screen.getByRole('navigation', { name: 'Main navigation' });
    expect(navigation.querySelectorAll('a')).toHaveLength(2);
    expect(screen.getByRole('link', { name: 'Dashboard' }).getAttribute('href')).toBe('/dashboard');
    expect(screen.getByRole('link', { name: 'Testing' }).getAttribute('href')).toBe('/testing');
    expect(screen.queryByText(/log ?in|sign ?in/i)).toBeNull();
    expect(screen.getByText('The page of the menu.')).toBeTruthy();
  });

});
