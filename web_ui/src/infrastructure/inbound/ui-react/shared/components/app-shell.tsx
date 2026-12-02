import Link from 'next/link';
import type { ReactNode } from 'react';
import { shellMessages } from '@/infrastructure/inbound/ui-react/shared/messages/shell.messages';

/** AppShell is the frame of every page: a header with the two menus, and the page below. There is no login. */
export function AppShell({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <div className="min-h-screen">
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <span className="font-semibold">{shellMessages.title}</span>
          <nav aria-label={shellMessages.navigationLabel} className="flex gap-4">
            <Link href="/dashboard" className="text-sm font-medium hover:underline">
              {shellMessages.dashboard}
            </Link>
            <Link href="/testing" className="text-sm font-medium hover:underline">
              {shellMessages.testing}
            </Link>
          </nav>
          <span className="text-xs text-muted-foreground">{shellMessages.localOnly}</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
    </div>
  );
}
