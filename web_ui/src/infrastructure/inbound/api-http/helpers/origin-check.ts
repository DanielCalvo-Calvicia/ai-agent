// =============================================================================
// ORIGIN CHECK
// =============================================================================

/**
 * isAllowedOrigin says whether a state-changing request comes from the site itself. It is a second
 * layer behind SameSite=Strict and the JSON-only content type, not a replacement for them.
 *
 * - A browser that sends Sec-Fetch-Site (all current ones) is believed: only `same-origin` passes (`none`,
 *   a user typing the address, passes too; it cannot carry a POST). `same-site` and `cross-site` are refused,
 *   so a sibling subdomain cannot post either.
 * - Otherwise a present Origin header must equal the site origin: `siteOrigin` when it is set, else the
 *   origin of the request URL. Behind a proxy the request URL may name an internal host, so set APP_ORIGIN.
 * - A request with neither header is not a browser cross-site request (a browser always sends Origin on
 *   a cross-origin POST), so it passes: servers, curl and tests are not blocked, they never ride the cookie of a victim.
 */
export function isAllowedOrigin(request: Request, siteOrigin: string | undefined): boolean {
  const fetchSite = request.headers.get('sec-fetch-site');
  if (fetchSite !== null) return fetchSite === 'same-origin' || fetchSite === 'none';

  const origin = request.headers.get('origin');
  if (origin === null) return true;
  return origin === (siteOrigin ?? originOfUrl(request.url));
}

function originOfUrl(url: string): string | null {
  try {
    return new URL(url).origin;
  } catch {
    return null;
  }
}
