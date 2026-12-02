// =============================================================================
// STREAM RESPONSE
// =============================================================================

/**
 * streamResponse hands the body of the service's event stream to the browser as it is: nothing is read or
 * held back here, so each event reaches the page when the service writes it. `no-transform` and
 * `X-Accel-Buffering` keep a proxy from collecting them.
 */
export function streamResponse(body: ReadableStream<Uint8Array>): Response {
  return new Response(body, {
    status: 200,
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-store, no-transform',
      'X-Accel-Buffering': 'no',
    },
  });
}
