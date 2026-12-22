// =============================================================================
// List Definition Names
// =============================================================================

/** ListDefinitionNamesInboundDTO says which kind of definition to list the names of. */
export interface ListDefinitionNamesInboundDTO {
  /** pack is the pack the definition lives in (ignored for a `price_list`, which belongs to no pack). */
  readonly pack: string;
  readonly kind: string;
}
