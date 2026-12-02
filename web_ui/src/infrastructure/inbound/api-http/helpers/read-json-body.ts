/** MAX_BODY_BYTES bounds the request body the API will read and parse. */
export const MAX_BODY_BYTES = 64 * 1024;

/**
 * readJsonBody parses the body of a request. It returns undefined when the content type is not
 * JSON, the body is larger than MAX_BODY_BYTES or it is not valid JSON. A declared Content-Length over
 * the limit is refused before anything is read, and a body without one (chunked) is read as a stream
 * that is cancelled once it passes the limit, so an oversized body is never held in memory. Requiring
 * JSON also makes cross-site form posts impossible (a JSON content type forces a CORS preflight).
 */
export async function readJsonBody(request: Request): Promise<unknown | undefined> {
  const contentType = request.headers.get('content-type') ?? '';
  if (!contentType.toLowerCase().startsWith('application/json')) return undefined;

  const declared = Number(request.headers.get('content-length'));
  if (Number.isFinite(declared) && declared > MAX_BODY_BYTES) return undefined;

  const text = await readCapped(request, MAX_BODY_BYTES);
  if (text === null) return undefined;
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

/** readCapped reads the body as text, or returns null as soon as it holds more than maxBytes bytes. */
async function readCapped(request: Request, maxBytes: number): Promise<string | null> {
  if (request.body === null) return '';
  const reader = request.body.getReader();
  const decoder = new TextDecoder();
  let received = 0;
  let text = '';
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    received += value.byteLength;
    if (received > maxBytes) {
      await reader.cancel();
      return null;
    }
    text += decoder.decode(value, { stream: true });
  }
  return text + decoder.decode();
}
