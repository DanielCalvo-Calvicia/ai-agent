"use client";

import { useSearchParams } from 'next/navigation';
import { TestingScreen } from '@/infrastructure/inbound/ui-react/testing/screens/testing-screen';
import { browserControllers } from './browser-controllers';

/** TestingProvider gives the Testing screen its controllers and reads `?session=` (where the Dashboard links to) from the address. */
export function TestingProvider() {
  const { testing, follower, traces, dashboard } = browserControllers();
  const session = useSearchParams().get('session') ?? undefined;
  return <TestingScreen testing={testing} follower={follower} traces={traces} switches={dashboard.switches} sessionFilter={session} />;
}
