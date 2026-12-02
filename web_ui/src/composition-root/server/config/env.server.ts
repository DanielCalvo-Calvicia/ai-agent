// =============================================================================
// SERVER ENVIRONMENT
// =============================================================================
// The only file that reads process.env for server settings. It validates once and
// exports a typed object; it never echoes a value, only the names of bad variables.

/** ServerEnv is the validated server configuration. */
export interface ServerEnv {
  /** agentBaseUrl is the service this project talks to, without a trailing slash. */
  readonly agentBaseUrl: string;
  /** adminToken is the bearer token of the internal routes; undefined when it is not set. Server only. */
  readonly adminToken: string | undefined;
  /** allowProduction lets the project answer when NODE_ENV is production (WEB_UI_ALLOW_PRODUCTION=1). */
  readonly allowProduction: boolean;
  /** production says whether NODE_ENV is production. */
  readonly production: boolean;
}

/** ServerConfigError lists the names of the variables that are missing or invalid. */
export class ServerConfigError extends Error {
  constructor(readonly variables: readonly string[]) {
    super(`invalid server configuration: ${variables.join(', ')}`);
    this.name = 'ServerConfigError';
  }
}

type Source = Readonly<Record<string, string | undefined>>;

const LOCAL_HOSTS = ['localhost', '127.0.0.1', '[::1]'];

/** isLocalHostName says whether a URL host name is a loopback address or a `.localhost` name. */
export function isLocalHostName(hostname: string): boolean {
  const lower = hostname.toLowerCase();
  return LOCAL_HOSTS.includes(lower) || lower.endsWith('.localhost');
}

/**
 * readServerEnv reads and validates the server configuration from source (process.env by default).
 * AI_AGENT_BASE_URL must be an http(s) URL with no credentials, path or query, on a local address
 * unless WEB_UI_ALLOW_REMOTE_AGENT=1. AI_AGENT_ADMIN_TOKEN is read as it is and never echoed.
 */
export function readServerEnv(source: Source = process.env): ServerEnv {
  const problems: string[] = [];

  const allowRemote = source.WEB_UI_ALLOW_REMOTE_AGENT?.trim() === '1';
  const agentBaseUrl = readAgentBaseUrl(source.AI_AGENT_BASE_URL, allowRemote);
  if (agentBaseUrl === null) problems.push('AI_AGENT_BASE_URL');

  if (problems.length > 0) throw new ServerConfigError(problems);

  const token = source.AI_AGENT_ADMIN_TOKEN?.trim();
  return {
    agentBaseUrl: agentBaseUrl!,
    adminToken: token === undefined || token === '' ? undefined : token,
    allowProduction: source.WEB_UI_ALLOW_PRODUCTION?.trim() === '1',
    production: source.NODE_ENV === 'production',
  };
}

/** readAgentBaseUrl returns the bare origin, or null when the value is missing, malformed or not allowed. */
function readAgentBaseUrl(value: string | undefined, allowRemote: boolean): string | null {
  const raw = value?.trim();
  if (raw === undefined || raw === '') return null;
  try {
    const url = new URL(raw);
    const httpUrl = url.protocol === 'http:' || url.protocol === 'https:';
    const bare = url.pathname === '/' && url.search === '' && url.hash === '' && url.username === '' && url.password === '';
    if (!httpUrl || !bare) return null;
    if (!allowRemote && !isLocalHostName(url.hostname)) return null;
    return url.origin;
  } catch {
    return null;
  }
}
