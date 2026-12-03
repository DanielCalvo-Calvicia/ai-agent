import { handleDashboardRequest } from '@/composition-root/server/containers/dashboard.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleDashboardRequest('readView', request);
