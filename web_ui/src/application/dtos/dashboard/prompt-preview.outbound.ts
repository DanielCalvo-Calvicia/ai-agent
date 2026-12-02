// =============================================================================
// Prompt Preview
// =============================================================================

/** PromptPreviewOutboundDTO is the final system prompt a step of a profile would send. It holds no user data. */
export interface PromptPreviewOutboundDTO {
  readonly prompt: string;
  readonly promptFile: string | undefined;
  readonly changedByProfile: boolean;
}
