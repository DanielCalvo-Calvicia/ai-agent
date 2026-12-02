import { useEffect, useState } from 'react';
import type { ReadTraceOutboundDTO, ReadTracePort } from '@/application/public/trace';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { ErrorState, UnavailableState } from '@/infrastructure/inbound/ui-react/shared/components/data-table/table-states';
import { errorText } from '@/infrastructure/inbound/ui-react/shared/messages/error.messages';
import { testingMessages } from '../testing.messages';
import { TraceTreeView } from '../trace/trace-tree-view';

/** TRACES_SWITCH is the variable of the service that decides whether the trace of a message is kept. */
export const TRACES_SWITCH = 'AI_AGENT_INTERNAL_TRACES';

/** FinishedTrace reads the whole trace of an older message when asked, and shows it as the same tree a live message has. */
export function FinishedTrace({ traceId, read, masked, autoLoad = false }: Readonly<{ traceId: string; read: ReadTracePort; masked: boolean; autoLoad?: boolean }>) {
  const [state, setState] = useState<{ status: 'idle' | 'loading' | 'ready' | 'unavailable' | 'failed'; trace?: ReadTraceOutboundDTO; code?: string }>({ status: autoLoad ? 'loading' : 'idle' });

  type TraceState = typeof state;
  const settle = (answer: Awaited<ReturnType<ReadTracePort['execute']>>): TraceState => {
    if (answer.ok) return { status: 'ready', trace: answer.value };
    const root = (answer.error.cause as { code?: string } | undefined)?.code ?? answer.error.code;
    return { status: root === 'SwitchOff' ? 'unavailable' : 'failed', code: root };
  };

  useEffect(() => {
    if (!autoLoad) return;
    let current = true;
    void read.execute({ traceId }).then((answer) => {
      if (current) setState(settle(answer));
    });
    return () => {
      current = false;
    };
    // settle only maps an answer to a state
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoLoad, read, traceId]);

  function load() {
    setState({ status: 'loading' });
    void read.execute({ traceId }).then((answer) => setState(settle(answer)));
  }

  if (state.status === 'idle') {
    return (
      <Button
        type="button"
        size="sm"
        variant="outline"
        onClick={load}
      >
        {testingMessages.exchange.showSteps}
      </Button>
    );
  }
  if (state.status === 'loading') return <p className="text-sm text-muted-foreground">{testingMessages.exchange.loadingSteps}</p>;
  if (state.status === 'unavailable') return <UnavailableState text={testingMessages.tracesOff} />;
  if (state.status === 'failed') return <ErrorState text={errorText(state.code)} code={state.code} />;
  return state.trace === undefined ? null : <TraceTreeView tree={state.trace.tree} events={state.trace.events} masked={masked} />;
}
