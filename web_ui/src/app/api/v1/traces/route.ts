import { handleTraceRequest } from '@/composition-root/server/containers/trace.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleTraceRequest('listTraces', request);
export const DELETE = (request: Request) => handleTraceRequest('forgetTraces', request);
