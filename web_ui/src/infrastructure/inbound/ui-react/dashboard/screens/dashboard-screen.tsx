import { useEffect, useState } from 'react';
import type { PreviewPromptPort, ReadSwitchStatusPort, ReadViewPort, ViewScreenPort } from '@/application/public/dashboard';
import type { DefinitionFormScreenPort, ListDefinitionNamesPort, ReadDefinitionPort } from '@/application/public/definitions';
import { useController } from '@/infrastructure/inbound/ui-react/shared/bindings/use-controller';
import { ErrorState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { dashboardMessages } from '../dashboard.messages';
import { DefinitionsPanel } from '../definitions/definitions-panel';
import { definitionsMessages } from '../definitions/definitions.messages';
import { PromptPreviewForm } from './prompt-preview-form';
import { SwitchesLine } from './switches-line';
import { ViewPanel } from './view-panel';

/** VIEW_TABS is the closed list of the views, in the order of the tabs. */
export const VIEW_TABS = ['sessions', 'profiles', 'flows', 'steps', 'models', 'prompts', 'schemas', 'mcp', 'configuration', 'usage'] as const;

/** DASHBOARD_SWITCH is the variable of the service that decides whether the views exist. */
export const DASHBOARD_SWITCH = 'AI_AGENT_INTERNAL_DASHBOARD';

/** DashboardScreen is the Dashboard menu: one tab per view, each a set of collapsible tables, and the prompt preview. It only renders what its controllers give. */
export function DashboardScreen({ view, preview, switches, definitions }: Readonly<{ view: ViewScreenPort; preview: PreviewPromptPort; switches: ReadSwitchStatusPort; definitions?: { readonly form: DefinitionFormScreenPort; readonly names: ListDefinitionNamesPort; readonly read: ReadDefinitionPort; readonly packs: ReadViewPort } }>) {
  const state = useController(view);
  const [onDefinitions, setOnDefinitions] = useState(false);

  useEffect(() => {
    void view.select(VIEW_TABS[0]);
  }, [view]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">{dashboardMessages.heading}</h1>
        <SwitchesLine switches={switches} />
      </div>
      <div role="tablist" aria-label={dashboardMessages.tabsLabel} className="flex flex-wrap gap-1">
        {VIEW_TABS.map((tab) => (
          <Button key={tab} role="tab" type="button" size="sm" variant={!onDefinitions && state.view === tab ? 'default' : 'outline'} aria-selected={!onDefinitions && state.view === tab} onClick={() => { setOnDefinitions(false); void view.select(tab); }}>
            {dashboardMessages.tabs[tab]}
          </Button>
        ))}
        {definitions === undefined ? null : (
          <Button role="tab" type="button" size="sm" variant={onDefinitions ? 'default' : 'outline'} aria-selected={onDefinitions} onClick={() => setOnDefinitions(true)}>
            {definitionsMessages.tab}
          </Button>
        )}
        <Button type="button" size="sm" variant="ghost" onClick={() => void view.refresh()}>
          {dashboardMessages.refresh}
        </Button>
      </div>
      {onDefinitions && definitions !== undefined ? <div role="tabpanel"><DefinitionsPanel form={definitions.form} names={definitions.names} read={definitions.read} packs={definitions.packs} /></div> : null}
      <div role="tabpanel" hidden={onDefinitions}>
        {state.status === 'loading' || state.status === 'idle' ? <p className="text-sm text-muted-foreground">{dashboardMessages.loading}</p> : null}
        {state.status === 'unavailable' ? <UnavailableState text={dashboardMessages.unavailable(DASHBOARD_SWITCH)} /> : null}
        {state.status === 'failed' ? <ErrorState text={errorText(state.errorCode)} code={state.errorCode} /> : null}
        {state.status === 'ready' && state.view !== undefined ? <ViewPanel view={state.view} content={state.content} /> : null}
      </div>
      {!onDefinitions && state.view === 'prompts' ? <PromptPreviewForm preview={preview} /> : null}
    </div>
  );
}
