// =============================================================================
// TABLE STATES
// =============================================================================

/** EmptyState says there is nothing to show. */
export function EmptyState({ text }: Readonly<{ text: string }>) {
  return <p className="py-3 text-sm text-muted-foreground">{text}</p>;
}

/** ErrorState shows a failure as words chosen from its code. */
export function ErrorState({ text, code }: Readonly<{ text: string; code?: string }>) {
  return (
    <p role="alert" className="rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm text-destructive">
      {text}
      {code === undefined ? null : <span className="ml-2 text-xs opacity-70">({code})</span>}
    </p>
  );
}

/** UnavailableState is the one line a view shows when the switch of its group is off in the service. */
export function UnavailableState({ text }: Readonly<{ text: string }>) {
  return (
    <p role="status" className="rounded-md border border-dashed px-3 py-2 text-sm text-muted-foreground">
      {text}
    </p>
  );
}
