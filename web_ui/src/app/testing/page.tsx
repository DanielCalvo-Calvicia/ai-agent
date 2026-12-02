import { Suspense } from 'react';
import { TestingProvider } from '@/composition-root/browser/providers/testing-provider';
import { AppShell } from '@/infrastructure/inbound/ui-react/shared/components/app-shell';

export default function TestingPage() {
  return (
    <AppShell>
      <Suspense>
        <TestingProvider />
      </Suspense>
    </AppShell>
  );
}
