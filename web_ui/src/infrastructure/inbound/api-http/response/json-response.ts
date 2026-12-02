// =============================================================================
// JSON RESPONSE
// =============================================================================

/** jsonResponse builds a JSON answer that must not be cached. */
export function jsonResponse(status: number, body: unknown, extra?: HeadersInit): Response {
  const headers = new Headers(extra);
  headers.set('Content-Type', 'application/json; charset=utf-8');
  headers.set('Cache-Control', 'no-store');
  return new Response(JSON.stringify(body), { status, headers });
}
