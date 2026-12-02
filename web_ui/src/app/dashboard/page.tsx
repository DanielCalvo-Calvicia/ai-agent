import { DashboardProvider } from '@/composition-root/browser/providers/dashboard-provider';
import { AppShell } from '@/infrastructure/inbound/ui-react/shared/components/app-shell';

export default function DashboardPage() {
  return (
    <AppShell>
      <DashboardProvider />
    </AppShell>
  );
}
