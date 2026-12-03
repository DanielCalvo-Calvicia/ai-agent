import { handleTraceRequest } from '@/composition-root/server/containers/trace.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleTraceRequest('readTrace', request);
export const DELETE = (request: Request) => handleTraceRequest('forgetTrace', request);
