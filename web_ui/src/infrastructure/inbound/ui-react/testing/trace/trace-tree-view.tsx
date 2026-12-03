import { useMemo, useState } from 'react';
import type { TraceEvent, TraceNode, TraceTree } from '@/application/public/trace';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { testingMessages } from '../testing.messages';
import { maskValues } from './mask-values';
import { ParsedBox } from './parsed-box';
import { nodeAnchor, TraceNodeView } from './trace-node-view';

const messages = testingMessages.tree;

function allPaths(nodes: readonly TraceNode[]): string[] {
  return nodes.flatMap((node) => [node.path, ...allPaths(node.children)]);
}

function findNode(nodes: readonly TraceNode[], wanted: (node: TraceNode) => boolean): TraceNode | undefined {
  for (const node of nodes) {
    if (wanted(node)) return node;
    const inside = findNode(node.children, wanted);
    if (inside !== undefined) return inside;
  }
  return undefined;
}

/** TraceTreeView shows the tree of one message, live or finished: the same component, because the tree is the same. */
export function TraceTreeView({ tree, events, masked, liveLabel }: Readonly<{ tree: TraceTree; events: readonly TraceEvent[]; masked: boolean; liveLabel?: string }>) {
  // What the user opened or closed by hand; a node nobody touched is open while it runs or where the flow stopped.
  const [overrides, setOverrides] = useState<Readonly<Record<string, boolean>>>({});
  const bySeq = useMemo(() => new Map(events.map((event) => [event.seq as number, event])), [events]);
  const isOpen = (node: TraceNode) => overrides[node.path] ?? (node.status === 'running' || node.highlighted);
  const setOne = (path: string, open: boolean) => setOverrides((current) => (current[path] === open ? current : { ...current, [path]: open }));
  const setAll = (open: boolean) => setOverrides(Object.fromEntries(allPaths(tree.steps).map((path) => [path, open])));

  function jump() {
    const target = findNode(tree.steps, (node) => node.status === 'running') ?? findNode(tree.steps, (node) => node.highlighted);
    if (target === undefined) return;
    setOne(target.path, true);
    document.getElementById(nodeAnchor(target.path))?.scrollIntoView?.({ block: 'center' });
  }

  const totals = messages.totals(tree.durationMs, tree.totalTokens, tree.costUsd);
  const context = messages.contextLine(tree.profile ?? '—', tree.flow ?? '—', tree.snapshotVersion === undefined ? '—' : String(tree.snapshotVersion), tree.profileHash === undefined ? '—' : tree.profileHash.slice(0, 12), tree.resumed);
  const shown = (value: unknown) => (masked ? maskValues(value) : value);

  return (
    <section aria-label={messages.heading} className="space-y-2 rounded-md border bg-card p-3" data-testid="trace-tree" data-status={tree.status}>
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-medium">{messages.heading}</h3>
        <span className="text-sm" data-testid="trace-status">
          {messages.status[tree.status]}
        </span>
        {liveLabel === undefined || liveLabel.length === 0 ? null : <span className="text-xs text-muted-foreground">{liveLabel}</span>}
        {totals.length === 0 ? null : <span className="text-xs text-muted-foreground">{totals}</span>}
      </div>
      {tree.stop === undefined ? null : <p className="text-sm text-destructive">{messages.stoppedAt(tree.stop.step ?? '—', tree.stop.kind, tree.stop.reason)}</p>}
      <p className="text-xs text-muted-foreground">{context}</p>
      <div className="flex flex-wrap gap-1">
        <Button type="button" size="sm" variant="outline" onClick={() => setAll(true)}>
          {messages.expandAll}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={() => setAll(false)}>
          {messages.collapseAll}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={jump}>
          {messages.jump}
        </Button>
      </div>
      <ParsedBox title={messages.clientRequest} value={shown(tree.request)} />
      {tree.steps.length === 0 ? <p className="text-sm text-muted-foreground">{messages.waiting}</p> : null}
      {tree.steps.map((node) => (
        <TraceNodeView key={node.path} node={node} events={bySeq} masked={masked} isOpen={isOpen} onToggle={setOne} />
      ))}
      {tree.response === undefined ? null : (
        <ParsedBox title={messages.clientResponse} value={shown(tree.response)} />
      )}
    </section>
  );
}
