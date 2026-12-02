import { describe, expect, it } from 'vitest';
import { ErrPreviewPromptFailed, ErrReadSwitchesFailed, ErrReadViewFailed } from '@/application/errors/dashboard';
import { ErrAgentUnreachable, ErrSwitchOff } from '@/application/errors/shared';
import { PreviewPromptService } from '@/application/services/dashboard/preview-prompt.service';
import { ReadSwitchStatusService } from '@/application/services/dashboard/read-switch-status.service';
import { ReadViewService } from '@/application/services/dashboard/read-view.service';
import { ViewScreenService } from '@/application/services/dashboard/view-screen.service';
import { ErrPromptSelectionInvalid, ErrViewNameInvalid } from '@/domain/dashboard/errors';
import { VIEW_NAMES } from '@/domain/dashboard/rules';
import { FakeDashboardGateway } from '../../fakes/ports';

describe('ReadView', () => {
  it('reads every view of the closed list and nothing else', async () => {
    const gateway = new FakeDashboardGateway();
    const read = new ReadViewService(gateway);
    for (const view of VIEW_NAMES) expect((await read.execute({ view })).ok).toBe(true);
    for (const view of ['secrets', '../admin', 'profiles/../../x', '', 'Profiles']) {
      const refused = await read.execute({ view });
      expect(!refused.ok && refused.error).toBe(ErrViewNameInvalid);
    }
    expect(gateway.viewCalls.map((call) => call.view)).toEqual([...VIEW_NAMES]);
  });

  it('reads one entry only of the views that have entries, and only a safe name', async () => {
    const gateway = new FakeDashboardGateway();
    const read = new ReadViewService(gateway);
    expect((await read.execute({ view: 'profiles', name: 'special' })).ok).toBe(true);
    expect((await read.execute({ view: 'flows', name: 'special_v1-0' })).ok).toBe(true);
    for (const bad of [{ view: 'usage', name: 'x' }, { view: 'profiles', name: '../x' }, { view: 'profiles', name: 'a/b' }]) {
      const refused = await read.execute(bad);
      expect(!refused.ok && refused.error).toBe(ErrViewNameInvalid);
    }
    expect(gateway.viewCalls).toEqual([
      { view: 'profiles', name: 'special' },
      { view: 'flows', name: 'special_v1-0' },
    ]);
  });

  it('wraps a failure', async () => {
    const gateway = new FakeDashboardGateway();
    gateway.failWith = ErrAgentUnreachable;
    const result = await new ReadViewService(gateway).execute({ view: 'usage' });
    expect(!result.ok && result.error).toEqual({ code: ErrReadViewFailed.code, cause: ErrAgentUnreachable });
  });
});

describe('PreviewPrompt and ReadSwitchStatus', () => {
  it('previews a step of a profile after checking both names', async () => {
    const gateway = new FakeDashboardGateway();
    const preview = new PreviewPromptService(gateway);
    const ok = await preview.execute({ profile: 'special', step: 'draft_writer' });
    expect(ok.ok && ok.value.prompt).toBe('prompt of special/draft_writer');
    const bad = await preview.execute({ profile: '', step: 'draft_writer' });
    expect(!bad.ok && bad.error).toBe(ErrPromptSelectionInvalid);
    gateway.failWith = ErrAgentUnreachable;
    const failed = await preview.execute({ profile: 'special', step: 'draft_writer' });
    expect(!failed.ok && failed.error.code).toBe(ErrPreviewPromptFailed.code);
  });

  it('says which groups exist', async () => {
    const gateway = new FakeDashboardGateway();
    const status = new ReadSwitchStatusService(gateway);
    const result = await status.execute();
    expect(result.ok && result.value.groups.filter((group) => group.on).map((group) => group.group)).toEqual(['dashboard', 'traces']);
    gateway.failWith = ErrAgentUnreachable;
    const failed = await status.execute();
    expect(!failed.ok && failed.error.code).toBe(ErrReadSwitchesFailed.code);
  });
});

describe('ViewScreenService', () => {
  it('goes loading then ready with the content', async () => {
    const screen = new ViewScreenService(new ReadViewService(new FakeDashboardGateway()));
    const seen: string[] = [];
    screen.subscribe(() => seen.push(screen.getState().status));
    await screen.select('profiles', 'special');
    expect(seen).toEqual(['loading', 'ready']);
    expect(screen.getState()).toMatchObject({ view: 'profiles', entry: 'special', status: 'ready', content: { name: 'special', rows: ['profiles'] } });
  });

  it('is unavailable, not failed, when the switch of the view is off, and failed for any other reason', async () => {
    const gateway = new FakeDashboardGateway();
    const screen = new ViewScreenService(new ReadViewService(gateway));
    gateway.failWith = ErrSwitchOff;
    await screen.select('usage');
    expect(screen.getState()).toMatchObject({ status: 'unavailable', content: undefined });
    gateway.failWith = ErrAgentUnreachable;
    await screen.select('usage');
    expect(screen.getState().status).toBe('failed');
    await screen.select('nonsense');
    expect(screen.getState()).toMatchObject({ status: 'failed', errorCode: ErrViewNameInvalid.code });
  });

  it('never lets the answer of an older request replace a newer one', async () => {
    const gateway = new FakeDashboardGateway();
    gateway.hold = true;
    const screen = new ViewScreenService(new ReadViewService(gateway));
    const first = screen.select('profiles');
    const second = screen.select('flows');
    gateway.holds[1]();
    await second;
    gateway.holds[0]();
    await first;
    expect(screen.getState()).toMatchObject({ view: 'flows', status: 'ready' });
    expect(screen.getState().content).toMatchObject({ rows: ['flows'] });
  });

  it('refreshes the selected view, and does nothing before one is selected', async () => {
    const gateway = new FakeDashboardGateway();
    const screen = new ViewScreenService(new ReadViewService(gateway));
    await screen.refresh();
    expect(gateway.viewCalls).toEqual([]);
    await screen.select('usage');
    await screen.refresh();
    expect(gateway.viewCalls).toHaveLength(2);
  });
});
