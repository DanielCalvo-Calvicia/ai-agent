// =============================================================================
// Read Definition
// =============================================================================

/** ReadDefinitionInboundDTO says which definition to read. */
export interface ReadDefinitionInboundDTO {
  /** pack is the pack the definition lives in (ignored for a `price_list`, which belongs to no pack). */
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
}
