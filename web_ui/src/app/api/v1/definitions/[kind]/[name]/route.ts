import { handleDefinitionsRequest } from '@/composition-root/server/containers/definitions.container';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export const GET = (request: Request) => handleDefinitionsRequest('readDefinition', request);
export const DELETE = (request: Request) => handleDefinitionsRequest('removeTagged', request);
