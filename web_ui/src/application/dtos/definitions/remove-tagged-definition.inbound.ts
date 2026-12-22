// =============================================================================
// Remove Tagged Definition
// =============================================================================

/** RemoveTaggedDefinitionInboundDTO says which tagged version to remove. */
export interface RemoveTaggedDefinitionInboundDTO {
  /** pack is the pack the definition lives in (ignored for a `price_list`, which belongs to no pack). */
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
}
