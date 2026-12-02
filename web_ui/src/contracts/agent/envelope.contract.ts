import '../api/v1/zod-setup';
import { z } from 'zod';

// =============================================================================
// AGENT ENVELOPE CONTRACT
// =============================================================================

// What the service answers. Checked against recordings of its real answers (tests/contracts/recorded). They are
// loose on purpose: a field the service adds later must not break the page, a field it removes does.

/** agentEnvelopeSchema is the envelope every answer of the service uses. */
export const agentEnvelopeSchema = z.looseObject({
  action: z.string().optional(),
  status: z.string(),
  status_code: z.number(),
  message: z.string().nullable().optional(),
  data: z.unknown(),
});

/** sessionStartDataSchema is the `data` of `/session/start`. */
export const sessionStartDataSchema = z.looseObject({ success: z.boolean(), session_id: z.string().nullable().optional() });
