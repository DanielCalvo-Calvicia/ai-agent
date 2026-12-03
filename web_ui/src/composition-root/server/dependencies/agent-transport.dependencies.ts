import { FetchAgentTransport, type AgentTransport } from '@/infrastructure/outbound/_shared/agent-http/agent-transport';
import type { ServerEnv } from '../config/env.server';

// =============================================================================
// AGENT TRANSPORT DEPENDENCIES
// =============================================================================

/** newAgentTransport builds the transport that reaches the service; fetchFn replaces fetch in tests. */
export function newAgentTransport(env: ServerEnv, fetchFn?: typeof fetch): AgentTransport {
  return new FetchAgentTransport(env.agentBaseUrl, fetchFn);
}
