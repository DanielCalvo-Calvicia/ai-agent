// =============================================================================
// AGENT TRANSPORT
// =============================================================================

// The only file of the web server that calls fetch to reach the service.

/** AgentRequest is one call to the service. `bearer` is sent as `Authorization: Bearer` and is never logged. */
export interface AgentRequest {
  readonly method: 'GET' | 'POST' | 'PUT' | 'DELETE';
  readonly path: string;
  readonly body?: unknown;
  readonly bearer?: string;
  readonly headers?: Readonly<Record<string, string>>;
  readonly timeoutMs?: number;
  readonly signal?: AbortSignal;
}

/** AgentReply is a status and the parsed JSON body, or undefined when the body is not JSON. */
export interface AgentReply {
  readonly status: number;
  readonly json: unknown;
}

/** AgentStreamReply is a status and the body of the answer as a stream, to be passed on without being read. */
export interface AgentStreamReply {
  readonly status: number;
  readonly body: ReadableStream<Uint8Array> | null;
}

/** AgentTransport calls the service; it throws when the service cannot be reached or the call times out. */
export interface AgentTransport {
  request(call: AgentRequest): Promise<AgentReply>;
  openStream(call: AgentRequest): Promise<AgentStreamReply>;
}

/** DEFAULT_AGENT_TIMEOUT_MS bounds a call to the service unless the call says otherwise. */
export const DEFAULT_AGENT_TIMEOUT_MS = 30_000;

/** FetchAgentTransport implements AgentTransport over fetch. A call is sent once: nothing is retried, so a message is never sent twice. */
export class FetchAgentTransport implements AgentTransport {
  constructor(
    private readonly baseUrl: string,
    private readonly fetchFn: typeof fetch = (...args) => fetch(...args),
  ) {}

  async request(call: AgentRequest): Promise<AgentReply> {
    const response = await this.fetchFn(`${this.baseUrl}${call.path}`, {
      method: call.method,
      headers: this.headersOf(call),
      body: call.body === undefined ? undefined : JSON.stringify(call.body),
      signal: AbortSignal.timeout(call.timeoutMs ?? DEFAULT_AGENT_TIMEOUT_MS),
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

  async openStream(call: AgentRequest): Promise<AgentStreamReply> {
    const response = await this.fetchFn(`${this.baseUrl}${call.path}`, {
      method: call.method,
      headers: { ...this.headersOf(call), Accept: 'text/event-stream' },
      signal: call.signal,
      cache: 'no-store',
    });
    return { status: response.status, body: response.body };
  }

  private headersOf(call: AgentRequest): Record<string, string> {
    const headers: Record<string, string> = { Accept: 'application/json', ...call.headers };
    if (call.body !== undefined) headers['Content-Type'] = 'application/json';
    if (call.bearer !== undefined) headers.Authorization = `Bearer ${call.bearer}`;
    return headers;
  }
}
