// =============================================================================
// LAUNCH SETTINGS
// =============================================================================
// The host and the port the web project listens on, read from WEB_UI_HOST and WEB_UI_PORT.
// The project is for a developer machine: a host that is not a local address is refused.

export const DEFAULT_HOST = '127.0.0.1';
export const DEFAULT_PORT = 9003;

const LOCAL_HOSTS = ['localhost', '127.0.0.1', '::1', '[::1]'];

/** isLocalHost says whether a host name is a loopback address or a `.localhost` name. */
export function isLocalHost(host) {
  const lower = host.toLowerCase();
  return LOCAL_HOSTS.includes(lower) || lower.endsWith('.localhost');
}

/**
 * readLaunchSettings returns { host, port } or throws an Error that names the variable that is wrong.
 * A value is never echoed back.
 */
export function readLaunchSettings(env) {
  const host = (env.WEB_UI_HOST ?? '').trim() || DEFAULT_HOST;
  if (!isLocalHost(host)) {
    throw new Error('WEB_UI_HOST must be a local address (127.0.0.1, localhost or ::1).');
  }
  const rawPort = (env.WEB_UI_PORT ?? '').trim();
  const port = rawPort === '' ? DEFAULT_PORT : Number(rawPort);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error('WEB_UI_PORT must be a whole number from 1 to 65535.');
  }
  return { host, port };
}
