// =============================================================================
// Preview Prompt
// =============================================================================

/** PreviewPromptInboundDTO says which step of which profile to preview. */
export interface PreviewPromptInboundDTO {
  readonly profile: string;
  readonly step: string;
}
