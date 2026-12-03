"use client";

import { DashboardScreen } from '@/infrastructure/inbound/ui-react/dashboard/screens/dashboard-screen';
import { browserControllers } from './browser-controllers';

/** DashboardProvider gives the Dashboard screen its controllers. It is the only place the page's route reaches the browser container. */
export function DashboardProvider() {
  const { dashboard, definitions } = browserControllers();
  return <DashboardScreen view={dashboard.view} preview={dashboard.preview} switches={dashboard.switches} definitions={definitions} />;
}
