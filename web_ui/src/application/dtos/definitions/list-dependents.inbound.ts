// =============================================================================
// List Dependents
// =============================================================================

/** ListDependentsInboundDTO says which definition's users to list. */
export interface ListDependentsInboundDTO {
  /** pack is the pack the definition lives in (ignored for a `price_list`, which belongs to no pack). */
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
}
