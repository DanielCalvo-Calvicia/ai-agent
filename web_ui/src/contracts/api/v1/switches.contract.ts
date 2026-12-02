import './zod-setup';
import { z } from 'zod';

// =============================================================================
// SWITCHES CONTRACT
// =============================================================================

/** SWITCHES_PATH is the route that says which internal groups of the service exist. */
export const SWITCHES_PATH = '/api/v1/switches';

/** switchStatusResponseSchema is the body of GET SWITCHES_PATH. */
export const switchStatusResponseSchema = z.strictObject({
  agentBaseUrl: z.string(),
  healthy: z.boolean(),
  groups: z.array(z.strictObject({ group: z.enum(['dashboard', 'traces', 'admin', 'docs']), on: z.boolean() })),
});
