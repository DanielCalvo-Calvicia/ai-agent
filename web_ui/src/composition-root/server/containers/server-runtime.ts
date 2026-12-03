import type { LoggerPort } from '@/application/public/shared';
import { ConsoleLogger } from '@/infrastructure/outbound/_shared/runtime/console-logger.adapter';
import { PerformanceClock } from '@/infrastructure/outbound/_shared/runtime/performance-clock.adapter';
import { UuidIdGenerator } from '@/infrastructure/outbound/_shared/runtime/uuid-id-generator.adapter';
import { jsonResponse } from '@/infrastructure/inbound/api-http/response/json-response';
import type { AgentTransport } from '@/infrastructure/outbound/_shared/agent-http/agent-transport';
import type { ClockPort, IdGeneratorPort } from '@/application/public/shared';
import { readServerEnv, ServerConfigError, type ServerEnv } from '../config/env.server';
import { newAgentTransport } from '../dependencies/agent-transport.dependencies';

// =============================================================================
// SERVER RUNTIME
// =============================================================================

/** ServerRuntime is what every server container shares: the settings, the transport to the service, the clock, the ids and the logger. */
export interface ServerRuntime {
  readonly env: ServerEnv;
  readonly logger: LoggerPort;
  readonly transport: AgentTransport;
  readonly clock: ClockPort;
  readonly ids: IdGeneratorPort;
  /** bearer gives the admin token of the internal routes, or undefined when none is set. It never leaves the server. */
  readonly bearer: () => string | undefined;
}

/** ServerOverrides replace the real parts in tests. */
export interface ServerOverrides {
  readonly env?: ServerEnv;
  readonly fetch?: typeof fetch;
  readonly logger?: LoggerPort;
  readonly clock?: ClockPort;
  readonly ids?: IdGeneratorPort;
}

/** createServerRuntime builds the runtime from the settings (read from the environment unless overrides give them). */
export function createServerRuntime(overrides: ServerOverrides = {}): ServerRuntime {
  const env = overrides.env ?? readServerEnv();
  return {
    env,
    logger: overrides.logger ?? new ConsoleLogger(),
    transport: newAgentTransport(env, overrides.fetch),
    clock: overrides.clock ?? new PerformanceClock(),
    ids: overrides.ids ?? new UuidIdGenerator(),
    bearer: () => env.adminToken,
  };
}

let shared: ServerRuntime | undefined;

/**
 * respondWithSharedRuntime runs a request on the runtime of the process, built the first time. A configuration
 * that is not valid answers `ServerMisconfigured` with the names of the bad variables in the log only.
 */
export async function respondWithSharedRuntime(run: (runtime: ServerRuntime) => Promise<Response>): Promise<Response> {
  try {
    shared ??= createServerRuntime();
  } catch (error) {
    if (error instanceof ServerConfigError) {
      new ConsoleLogger().error('server.misconfigured', { variables: error.variables.join(',') });
      return jsonResponse(500, { error: { code: 'ServerMisconfigured' } });
    }
    throw error;
  }
  return run(shared);
}
