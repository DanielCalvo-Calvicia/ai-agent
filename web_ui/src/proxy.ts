import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';
import { buildContentSecurityPolicy } from '@/composition-root/server/config/content-security-policy';
import { shouldAnswerNotFound } from '@/composition-root/server/config/production-guard';

/**
 * proxy answers 404 to everything when the project is built for production without WEB_UI_ALLOW_PRODUCTION=1,
 * and otherwise sets the Content-Security-Policy of every page (it carries a nonce that is new for each response).
 * There is no login: the project listens on a local address only.
 */
export function proxy(request: NextRequest) {
  if (shouldAnswerNotFound(process.env)) {
    return new NextResponse('Not found', { status: 404 });
  }
  if (request.nextUrl.pathname.startsWith('/api')) {
    return NextResponse.next();
  }
  const nonce = btoa(crypto.randomUUID());
  const policy = buildContentSecurityPolicy({ nonce, development: process.env.NODE_ENV !== 'production' });
  const requestHeaders = new Headers(request.headers);
  requestHeaders.set('Content-Security-Policy', policy);
  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set('Content-Security-Policy', policy);
  return response;
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
