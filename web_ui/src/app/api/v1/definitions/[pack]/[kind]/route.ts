import { handleDefinitionsRequest } from '@/composition-root/server/containers/definitions.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleDefinitionsRequest('listNames', request);
export const POST = (request: Request) => handleDefinitionsRequest('createTagged', request);
