import type { LoggerPort } from '@/application/public/shared';

// =============================================================================
// HANDLER OPTIONS
// =============================================================================

/** HandlerOptions are what every route needs besides its port. */
export interface HandlerOptions {
  readonly logger: LoggerPort;
  /** siteOrigin is the origin the page is served from; when omitted the origin of the request URL is used. */
  readonly siteOrigin?: string;
}

/** RouteHandler is a Web-standard handler, valid under any server framework. */
export type RouteHandler = (request: Request) => Promise<Response>;
