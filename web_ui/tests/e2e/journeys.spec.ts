import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';

// Three journeys against the web server and a fake service (recorded answers; no model).

const AGENT = `http://127.0.0.1:${process.env.FAKE_AGENT_PORT ?? '7997'}`;

// The development token the recorded `chat` profile holds (the Testing menu fills it in when the profile is chosen).
const recordedProfiles = JSON.parse(readFileSync(join(process.cwd(), 'tests', 'contracts', 'recorded', 'dashboard-profiles.json'), 'utf8')) as { json: { data: { content: { name: string; pack: string; declaration: { token?: string } }[] } } };
const CHAT_TOKEN = recordedProfiles.json.data.content.find((profile) => profile.name === 'default-chat')?.declaration.token ?? '';

test('the Dashboard shows the views of the service and the prompt preview', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  await expect(page.getByText(/switches: dashboard ✔ traces ✔ admin ✔ docs ✖/)).toBeVisible();

  await page.getByRole('tab', { name: 'Profiles' }).click();
  await expect(page.getByTestId('view-profiles').locator('td').filter({ hasText: /^default-chat/ }).first()).toBeVisible();
  await expect(page.getByTestId('view-profiles').getByLabel('Pack')).toBeVisible();
  await page.getByRole('tab', { name: 'Flows' }).click();
  await expect(page.getByTestId('view-flows').locator('td').filter({ hasText: /^default\/conversation/ }).first()).toBeVisible();
  await page.getByRole('tab', { name: 'Steps' }).click();
  await expect(page.getByTestId('view-steps').locator('td').filter({ hasText: /^default\/triage_specialist/ }).first()).toBeVisible();
  await page.getByRole('tab', { name: 'Models' }).click();
  await expect(page.getByTestId('view-models').locator('td').filter({ hasText: 'claude-haiku-4-5' }).first()).toBeVisible();

  await page.getByRole('tab', { name: 'Prompts' }).click();
  await page.getByLabel('Profile').fill('default-chat');
  await page.getByLabel('Step').fill('draft_writer');
  await page.getByRole('button', { name: 'Show the prompt' }).click();
  await expect(page.getByTestId('prompt-preview')).toContainText('DRAFT WRITER');
});

test('Testing: a session, a profile chosen from the dropdown with its token filled in, and its steps followed live', async ({ page, request }) => {
  await page.goto('/testing');
  await expect(page.getByRole('note')).toContainText('Real models cost money');
  await page.getByRole('button', { name: 'Start session' }).click();
  await expect(page.getByTestId('session-line')).toContainText('Session session-1');

  const profile = page.getByRole('combobox', { name: 'Profile' });
  await expect(profile.locator('option')).toHaveCount(9);
  await expect(profile).toHaveValue('default-default');
  await expect(page.getByLabel('Profile token')).toHaveValue('');
  await profile.selectOption('default-chat');
  await expect(page.getByLabel('Profile token')).toHaveValue(CHAT_TOKEN);
  expect(CHAT_TOKEN.length).toBeGreaterThan(20);
  await page.getByLabel('Message', { exact: true }).fill('hola');
  await page.getByRole('button', { name: 'Send', exact: true }).click();

  const exchange = page.getByTestId('exchange-1');
  await expect(exchange).toBeVisible();
  await expect(exchange).toContainText('The final answer.');
  await expect(exchange.getByTestId('exchange-1-time')).toContainText('in total');
  const tree = exchange.getByTestId('trace-tree');
  await expect(tree.getByTestId('trace-status')).toHaveText('completed');
  await expect(tree.getByTestId('node-triage_specialist')).toHaveAttribute('data-status', 'ended');
  await expect(tree.getByTestId('node-editor_in_chief')).toHaveAttribute('data-status', 'ended');

  // The token went to the service in the body of the message and is nowhere on the page.
  await expect(exchange).not.toContainText(CHAT_TOKEN);
  const seen = (await (await request.get(`${AGENT}/__seen`)).json()) as { path: string; authorization: string | null; body?: { token?: string; request_id?: string } }[];
  const sent = seen.find((call) => call.path === '/session/message');
  expect(sent?.body?.token).toBe(CHAT_TOKEN);
  expect((sent?.body as { profile?: string })?.profile).toBe('default-chat');
  expect(sent?.authorization).toBeNull();
  expect(sent?.body?.request_id).toMatch(/^[0-9a-f-]{36}$/);

  await page.getByRole('button', { name: 'Hide values' }).or(page.getByLabel('Hide values')).first().check();
  await page.getByRole('button', { name: 'End session' }).click();
  await expect(page.getByTestId('session-line')).toContainText('No session');
});

test('Definitions: a new tagged version is created, and removed again; an original cannot be removed', async ({ page }) => {
  await page.goto('/dashboard');
  await page.getByRole('tab', { name: 'Definitions' }).click();
  const original = page.getByTestId('definition-chat');
  await expect(original).toBeVisible();
  await expect(original.getByRole('button', { name: 'Remove' })).toHaveCount(0);

  await original.getByRole('button', { name: 'New version' }).click();
  const form = page.getByTestId('definition-form');
  await expect(form.getByLabel('Tag', { exact: true })).toHaveValue('v1-0');
  await expect(form.getByRole('heading')).toContainText('pack default');
  await form.getByLabel('About', { exact: true }).fill('Edited in the end-to-end journey');
  await form.getByRole('button', { name: 'Create the new version' }).click();
  await expect(page.getByTestId('saved')).toContainText('packs/default/profiles/chat_v1_0.json');

  const made = page.getByTestId('definition-chat_v1_0');
  await expect(made).toBeVisible();
  await made.getByRole('button', { name: 'Remove' }).click();
  await made.getByRole('button', { name: 'Confirm: remove it' }).click();
  await expect(page.getByTestId('definition-chat_v1_0')).toHaveCount(0);
  await expect(page.getByTestId('definition-chat')).toBeVisible();
});
