import type { ReactNode } from 'react';

// =============================================================================
// COLLAPSIBLE SECTION
// =============================================================================

/** CollapsibleSection is a titled block that can be folded; it starts open, so nothing is hidden until the user folds it. */
export function CollapsibleSection({ title, summary, children }: Readonly<{ title: string; summary?: string; children: ReactNode }>) {
  return (
    <details open className="rounded-md border bg-card">
      <summary className="cursor-pointer px-3 py-2 font-medium">
        {title}
        {summary === undefined ? null : <span className="ml-2 text-sm font-normal text-muted-foreground">{summary}</span>}
      </summary>
      <div className="px-3 pb-3">{children}</div>
    </details>
  );
}
