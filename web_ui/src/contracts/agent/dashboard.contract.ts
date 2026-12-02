import '../api/v1/zod-setup';
import { z } from 'zod';

// =============================================================================
// AGENT DASHBOARD CONTRACT
// =============================================================================

/** agentViewSchema is `GET /internal/dashboard/{view}`. */
export const agentViewSchema = z.looseObject({ data: z.looseObject({ view: z.string(), content: z.unknown() }) });

/** agentPromptPreviewSchema is `GET /internal/dashboard/prompts/preview`. */
export const agentPromptPreviewSchema = z.looseObject({
  data: z.looseObject({
    content: z.looseObject({ prompt: z.string(), prompt_file: z.string().nullable().optional(), changed_by_profile: z.boolean() }),
  }),
});
