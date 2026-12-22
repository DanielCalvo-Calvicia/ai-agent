import { handleDefinitionsRequest } from '@/composition-root/server/containers/definitions.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleDefinitionsRequest('listDependents', request);
