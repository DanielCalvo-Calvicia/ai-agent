import { useState } from 'react';
import type { TraceEvent, TraceNode } from '@/application/public/trace';
import { Button } from '@/infrastructure/inbound/ui-react/shared/design-system-shadcn/button';
import { testingMessages } from '../testing.messages';
import { maskValues } from './mask-values';
import { NodeDetail } from './node-detail';

const messages = testingMessages.tree;

/** SYMBOLS mark the state of a node. */
const SYMBOLS: Readonly<Record<string, string>> = { pending: '…', running: '▶', ended: '✔', failed: '✖', skipped: '⊘', stopped: '■' };

/** nodeAnchor is the id of the element of a node, so the controls can scroll to it. */
export function nodeAnchor(path: string): string {
  return `trace-node-${path.replace(/[^A-Za-z0-9_-]/g, '_')}`;
}

/** TraceNodeView is one node of the tree: its state, time and numbers in the title, its calls and events inside. */
export function TraceNodeView({
  node,
  events,
  masked,
  isOpen,
  onToggle,
}: Readonly<{ node: TraceNode; events: ReadonlyMap<number, TraceEvent>; masked: boolean; isOpen: (node: TraceNode) => boolean; onToggle: (path: string, open: boolean) => void }>) {
  const [copied, setCopied] = useState(false);
  const title = node.kind === 'step' ? `${node.index} ${node.name}` : `${node.kind === 'model_call' ? 'model' : 'tool'} ${node.name}`;
  const facts = [
    node.durationMs === undefined ? '' : `${(node.durationMs / 1000).toFixed(2)} s`,
    node.totalTokens === undefined ? '' : messages.tokens(node.totalTokens),
    node.costUsd === undefined ? '' : `$${node.costUsd.toFixed(6)}`,
    node.attempt > 1 && node.kind === 'step' ? messages.attempts(node.attempt) : '',
    node.retries > 0 ? messages.retries(node.retries) : '',
    node.fallbacks > 0 ? messages.fallbacks(node.fallbacks) : '',
  ].filter((fact) => fact.length > 0);
  const fields = [node.reads.length > 0 ? `${messages.reads}: ${node.reads.join(', ')}` : '', node.wrote.length > 0 ? `${messages.wrote}: ${node.wrote.join(', ')}` : ''].filter((line) => line.length > 0);

  async function copy() {
    const marks = new Set(node.events.map((mark) => mark.seq));
    const body = { node, events: [...events.values()].filter((event) => marks.has(event.seq)) };
    await navigator.clipboard.writeText(JSON.stringify(masked ? maskValues(body) : body, null, 2));
    setCopied(true);
  }

  return (
    <details
      id={nodeAnchor(node.path)}
      open={isOpen(node)}
      onToggle={(event) => onToggle(node.path, (event.currentTarget as HTMLDetailsElement).open)}
      className={`rounded border ${node.highlighted ? 'border-destructive bg-destructive/5' : 'bg-card'}`}
      data-status={node.status}
      data-testid={`node-${node.path}`}
    >
      <summary className="cursor-pointer px-2 py-1 text-sm">
        <span aria-label={messages.nodeState[node.status]}>{SYMBOLS[node.status]}</span> <span className="font-medium">{title}</span>{' '}
        <span className="text-xs text-muted-foreground">{messages.nodeState[node.status]}{facts.length > 0 ? ` · ${facts.join(' · ')}` : ''}</span>
        {node.note === undefined ? null : <span className="ml-2 text-xs text-muted-foreground">({node.note})</span>}
      </summary>
      <div className="space-y-2 px-2 pb-2">
        {fields.length === 0 ? null : <p className="text-xs text-muted-foreground">{fields.join(' · ')}</p>}
        <NodeDetail node={node} events={events} masked={masked} />
        {node.children.map((child) => (
          <TraceNodeView key={child.path} node={child} events={events} masked={masked} isOpen={isOpen} onToggle={onToggle} />
        ))}
        <Button type="button" size="sm" variant="ghost" onClick={() => void copy()}>
          {copied ? messages.copied : messages.copy}
        </Button>
      </div>
    </details>
  );
}
