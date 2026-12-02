// =============================================================================
// HTTP TRANSPORT
// =============================================================================

// The only file of the browser clients that calls fetch.

/** TransportReply is a status and the parsed JSON body, or undefined when the body is not JSON. */
export interface TransportReply {
  readonly status: number;
  readonly json: unknown;
}

/** HttpTransport sends one request to this project's own server; it throws when the network fails or the call times out. */
export interface HttpTransport {
  request(method: 'GET' | 'POST' | 'DELETE', path: string, body?: unknown): Promise<TransportReply>;
}

/** DEFAULT_TIMEOUT_MS bounds each call unless the transport is given another bound. */
export const DEFAULT_TIMEOUT_MS = 30_000;

/** MESSAGE_TIMEOUT_MS bounds the sending of a message: the service chains several model calls before it answers. */
export const MESSAGE_TIMEOUT_MS = 130_000;

/** FetchTransport implements HttpTransport over fetch on the same origin. A request is sent once: nothing is retried, so a message is never sent twice. */
export class FetchTransport implements HttpTransport {
  constructor(
    private readonly baseUrl: string = '',
    private readonly fetchFn: typeof fetch = (...args) => fetch(...args),
    private readonly timeoutMs: number = DEFAULT_TIMEOUT_MS,
  ) {}

  async request(method: 'GET' | 'POST' | 'DELETE', path: string, body?: unknown): Promise<TransportReply> {
    const headers: Record<string, string> = { Accept: 'application/json' };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    const response = await this.fetchFn(`${this.baseUrl}${path}`, {
      method,
      credentials: 'same-origin',
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(this.timeoutMs),
      cache: 'no-store',
    });
    let json: unknown;
    try {
      json = await response.json();
    } catch {
      json = undefined;
    }
    return { status: response.status, json };
  }
}
