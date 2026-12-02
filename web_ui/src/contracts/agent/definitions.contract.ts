import '../api/v1/zod-setup';
import { z } from 'zod';

// =============================================================================
// AGENT DEFINITIONS CONTRACT
// =============================================================================

/** agentDefinitionResultSchema is what every admin route answers in `data`. */
export const agentDefinitionResultSchema = z.looseObject({
  data: z.looseObject({
    success: z.boolean(),
    message: z.string().nullable().optional(),
    error_code: z.string().nullable().optional(),
    version: z.number().nullable().optional(),
    problems: z.array(z.unknown()).optional(),
    names: z.array(z.string()).optional(),
    content: z.unknown().optional(),
  }),
});
