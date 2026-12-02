import { PROMPT_PREVIEW_PATH } from '@/contracts/api/v1/dashboard/dashboard.contract';
import type { PreviewPromptPort } from '@/application/public/dashboard';
import { defineRoute } from '../helpers/define-route';
import type { HandlerOptions } from '../helpers/handler-options';
import { queryOf } from '../helpers/path-params';

// =============================================================================
// PREVIEW PROMPT ROUTE
// =============================================================================

/** PREVIEW_PROMPT_ROUTE declares where the prompt-preview handler is served. */
export const PREVIEW_PROMPT_ROUTE = { method: 'GET', path: PROMPT_PREVIEW_PATH } as const;

/** createPreviewPromptHandler reads the final system prompt of a step of a profile (`?profile=&step=`). */
export function createPreviewPromptHandler(previewPrompt: PreviewPromptPort, options: HandlerOptions) {
  return defineRoute(
    {
      name: 'preview-prompt',
      method: 'GET',
      parse: async (request) => {
        const profile = queryOf(request, 'profile');
        const step = queryOf(request, 'step');
        return profile === undefined || step === undefined ? undefined : { profile, step };
      },
      run: (input) => previewPrompt.execute(input),
      toBody: (value) => value,
    },
    options,
  );
}
