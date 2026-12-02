import { useEffect, useState } from 'react';
import type { ForgetTracesPort, ListTracesPort, ReadTracePort, TraceListOutboundDTO } from '@/application/public/trace';
import { DataTable } from '@/infrastructure/inbound/ui-react/shared/components/data-table/data-table';
import { ErrorState, EmptyState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { testingMessages } from '../testing.messages';
import { FinishedTrace } from './finished-trace';

const messages = testingMessages.session;

/** SessionTraces lists the messages the service keeps for one session (the Dashboard links here) and opens any of them as the same tree. */
export function SessionTraces({ sessionId, list, read, forget, masked }: Readonly<{ sessionId: string; list: ListTracesPort; read: ReadTracePort; forget: ForgetTracesPort; masked: boolean }>) {
  const [state, setState] = useState<{ status: 'loading' | 'ready' | 'unavailable' | 'failed'; traces?: TraceListOutboundDTO['traces']; code?: string }>({ status: 'loading' });
  const [opened, setOpened] = useState<readonly string[]>([]);
  const [note, setNote] = useState('');

  useEffect(() => {
    let current = true;
    void list.execute({ sessionId }).then((answer) => {
      if (!current) return;
      if (answer.ok) return setState({ status: 'ready', traces: answer.value.traces });
      const root = (answer.error.cause as { code?: string } | undefined)?.code ?? answer.error.code;
      setState({ status: root === 'SwitchOff' ? 'unavailable' : 'failed', code: root });
    });
    return () => {
      current = false;
    };
  }, [list, sessionId]);

  async function forgetOne(traceId: string | undefined) {
    const answer = await forget.execute({ traceId });
    if (!answer.ok) return setNote(errorText((answer.error.cause as { code?: string } | undefined)?.code ?? answer.error.code));
    setNote(messages.forgotten(answer.value.count));
    setState((before) => ({ ...before, traces: traceId === undefined ? [] : (before.traces ?? []).filter((trace) => trace.traceId !== traceId) }));
  }

  const columns = [
    { key: 'id', header: messages.columns.id },
    { key: 'profile', header: messages.columns.profile },
    { key: 'started', header: messages.columns.started },
    { key: 'status', header: messages.columns.status },
    { key: 'events', header: messages.columns.events },
  ];
  const traces = state.traces ?? [];

  return (
    <section aria-label={messages.heading(sessionId)} className="space-y-2 rounded-md border bg-card p-3" data-testid="session-traces">
      <h2 className="font-medium">{messages.heading(sessionId)}</h2>
      {state.status === 'unavailable' ? <UnavailableState text={testingMessages.tracesOff} /> : null}
      {state.status === 'failed' ? <ErrorState text={errorText(state.code)} code={state.code} /> : null}
      {state.status === 'ready' && traces.length === 0 ? <EmptyState text={messages.none} /> : null}
      {state.status === 'ready' && traces.length > 0 ? (
        <>
          <DataTable
            tableId="session-traces"
            columns={columns}
            rows={traces.map((trace) => ({ id: trace.traceId, cells: { id: trace.traceId, profile: trace.profile, started: trace.startedAt, status: trace.status, events: trace.events } }))}
          />
          <div className="flex flex-wrap gap-2">
            {traces.map((trace) => (
              <span key={trace.traceId} className="flex items-center gap-1">
                <Button type="button" size="sm" variant="outline" onClick={() => setOpened((before) => (before.includes(trace.traceId) ? before : [...before, trace.traceId]))}>
                  {messages.open}: {trace.traceId.slice(0, 8)}
                </Button>
                <Button type="button" size="sm" variant="ghost" onClick={() => void forgetOne(trace.traceId)}>
                  {messages.forget}
                </Button>
              </span>
            ))}
            <Button type="button" size="sm" variant="ghost" onClick={() => void forgetOne(undefined)}>
              {messages.forgetAll}
            </Button>
          </div>
        </>
      ) : null}
      {note.length === 0 ? null : <p className="text-xs text-muted-foreground">{note}</p>}
      {opened.map((traceId) => (
        <FinishedTrace key={traceId} traceId={traceId} read={read} masked={masked} autoLoad />
      ))}
    </section>
  );
}
