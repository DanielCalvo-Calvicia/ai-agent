import { useEffect, useState } from 'react';
import type { ReadSwitchStatusPort } from '@/application/public/dashboard';
import type { FollowTracePort, ForgetTracesPort, ListTracesPort, ReadTracePort } from '@/application/public/trace';
import type { TestingScreenPort } from '@/application/public/testing';
import { useController } from '@/infrastructure/inbound/ui-react/shared/bindings/use-controller';
import { ErrorState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { testingMessages } from '../testing.messages';
import { TraceTreeView } from '../trace/trace-tree-view';
import { ClientForm } from './client-form';
import { ExchangePanel } from './exchange-panel';
import { FinishedTrace } from './finished-trace';
import { SessionTraces } from './session-traces';

/** TestingScreen is the Testing menu: the client, each message with its request, response and time, and the tree of its steps, live while it runs. It only renders what its controllers give. */
export function TestingScreen({
  testing,
  follower,
  traces,
  switches,
  sessionFilter,
}: Readonly<{
  testing: TestingScreenPort;
  follower: FollowTracePort;
  traces: { readonly list: ListTracesPort; readonly read: ReadTracePort; readonly forget: ForgetTracesPort };
  switches: ReadSwitchStatusPort;
  sessionFilter?: string;
}>) {
  const state = useController(testing);
  const live = useController(follower);
  const [masked, setMasked] = useState(false);
  const [tracesOn, setTracesOn] = useState<boolean | undefined>(undefined);

  useEffect(() => {
    let current = true;
    void switches.execute().then((answer) => {
      if (current) setTracesOn(answer.ok ? answer.value.groups.some((group) => group.group === 'traces' && group.on) : undefined);
    });
    return () => {
      current = false;
    };
  }, [switches]);

  const running = state.sending && state.currentTraceId !== undefined && !state.entries.some((entry) => entry.traceId === state.currentTraceId);
  const liveTree = live.traceId === state.currentTraceId && live.tree !== undefined ? live.tree : undefined;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-xl font-semibold">{testingMessages.heading}</h1>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={masked} onChange={(event) => setMasked(event.target.checked)} />
          {testingMessages.tree.mask}
        </label>
      </div>
      <p className="rounded-md border border-dashed px-3 py-2 text-sm text-muted-foreground" role="note">
        {testingMessages.costWarning}
      </p>
      {tracesOn === false ? <UnavailableState text={testingMessages.tracesOff} /> : null}
      <ClientForm testing={testing} />
      {sessionFilter === undefined ? null : <SessionTraces sessionId={sessionFilter} list={traces.list} read={traces.read} forget={traces.forget} masked={masked} />}
      <div className="space-y-3">
        {state.entries.map((entry, index) => {
          const isCurrent = entry.traceId === state.currentTraceId;
          return (
            <ExchangePanel key={entry.traceId} number={index + 1} profile={String(entry.request.profile ?? '')} text={entry.text} request={entry.request} httpStatus={entry.httpStatus} envelope={entry.envelope} elapsedMs={entry.elapsedMs} success={entry.success} response={entry.response}>
              {tracesOn === false ? null : isCurrent && liveTree !== undefined ? (
                <TraceTreeView tree={liveTree} events={live.events} masked={masked} liveLabel={testingMessages.tree.live[live.status]} />
              ) : (
                <FinishedTrace traceId={entry.traceId} read={traces.read} masked={masked} />
              )}
              {isCurrent && live.status === 'failed' && tracesOn !== false ? (
                <div className="flex items-center gap-2">
                  <ErrorState text={errorText(live.errorCode)} code={live.errorCode} />
                  <Button type="button" size="sm" variant="outline" onClick={() => follower.retry()}>
                    {testingMessages.tree.retryStream}
                  </Button>
                </div>
              ) : null}
            </ExchangePanel>
          );
        })}
        {running ? (
          <section className="space-y-2 rounded-md border bg-card p-3" data-testid="running-message">
            <p className="text-sm">{testingMessages.exchange.running}</p>
            {tracesOn === false ? null : liveTree !== undefined ? <TraceTreeView tree={liveTree} events={live.events} masked={masked} liveLabel={testingMessages.tree.live[live.status]} /> : <p className="text-sm text-muted-foreground">{testingMessages.tree.live[live.status] || testingMessages.tree.waiting}</p>}
          </section>
        ) : null}
      </div>
    </div>
  );
}
