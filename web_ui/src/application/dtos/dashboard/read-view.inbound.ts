// =============================================================================
// Read View
// =============================================================================

/** ReadViewInboundDTO says which view to read, and, for a view that has entries, which one. */
export interface ReadViewInboundDTO {
  readonly view: string;
  readonly name?: string;
}
