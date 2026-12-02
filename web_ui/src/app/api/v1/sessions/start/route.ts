import { handleTestingRequest } from '@/composition-root/server/containers/testing.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const POST = (request: Request) => handleTestingRequest('startSession', request);
