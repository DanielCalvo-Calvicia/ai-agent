// =============================================================================
// PATH PARAMS
// =============================================================================

/**
 * segmentsAfter returns the decoded segments of the path that follow the first segment equal to marker
 * (`/api/v1/traces/abc/stream` after `traces` is `['abc', 'stream']`). Reading them from the URL keeps the
 * handlers independent of the framework that serves them. A segment that cannot be decoded is returned as an empty one.
 */
export function segmentsAfter(request: Request, marker: string): readonly string[] {
  const parts = new URL(request.url).pathname.split('/').filter((part) => part.length > 0);
  const at = parts.indexOf(marker);
  if (at < 0) return [];
  return parts.slice(at + 1).map((part) => {
    try {
      return decodeURIComponent(part);
    } catch {
      return '';
    }
  });
}

/** queryOf returns one query parameter of the request, or undefined. */
export function queryOf(request: Request, name: string): string | undefined {
  return new URL(request.url).searchParams.get(name) ?? undefined;
}
