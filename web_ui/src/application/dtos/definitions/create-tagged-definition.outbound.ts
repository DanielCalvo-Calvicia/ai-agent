// =============================================================================
// Create Tagged Definition
// =============================================================================

/** CreateTaggedDefinitionOutboundDTO is every definition the chain created, in the order it was created. */
export interface CreateTaggedDefinitionOutboundDTO {
  readonly created: readonly {
    readonly pack: string;
    readonly kind: string;
    readonly name: string;
    /** file is the file the service wrote under `resources/`, relative to the folder of the service (`packs/<pack>/...`). */
    readonly file: string;
  }[];
}
