import type { TraceEvent, TraceNode } from '@/application/public/trace';
import { testingMessages } from '../testing.messages';
import { maskValues } from './mask-values';
import { ParsedBox } from './parsed-box';

/** NodeDetail lists the events of one node, each with its label and its data, so the input, the prompt, the answer and the state diff are all there. */
export function NodeDetail({ node, events, masked }: Readonly<{ node: TraceNode; events: ReadonlyMap<number, TraceEvent>; masked: boolean }>) {
  const own = node.events.map((mark) => events.get(mark.seq)).filter((event): event is TraceEvent => event !== undefined);
  if (own.length === 0) return <p className="text-xs text-muted-foreground">{testingMessages.tree.noEvents}</p>;
  return (
    <div className="space-y-1">
      {own.map((event) => (
        <ParsedBox
          key={event.seq}
          title={
            <span className="text-xs">
              <span className="text-muted-foreground">#{event.seq}</span> {testingMessages.events[event.type] ?? event.type}
            </span>
          }
          value={masked ? maskValues(event.data) : event.data}
        />
      ))}
    </div>
  );
}
