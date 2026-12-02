import '../zod-setup';
import { z } from 'zod';

// =============================================================================
// DASHBOARD CONTRACT
// =============================================================================

/** dashboardViewPath is the route of one view; an entry of a view is given as the query `?name=`. */
export function dashboardViewPath(view: string): string {
  return `/api/v1/dashboard/${encodeURIComponent(view)}`;
}

/** PROMPT_PREVIEW_PATH is the route of the prompt preview (`?profile=&step=`). */
export const PROMPT_PREVIEW_PATH = '/api/v1/dashboard/prompt-preview';

/** viewResponseSchema is what a view of the service holds, as the service gave it. */
export const viewResponseSchema = z.strictObject({ view: z.string(), content: z.unknown() });

/** promptPreviewResponseSchema is the final system prompt of a step of a profile. */
export const promptPreviewResponseSchema = z.strictObject({
  prompt: z.string(),
  promptFile: z.string().optional(),
  changedByProfile: z.boolean(),
});
