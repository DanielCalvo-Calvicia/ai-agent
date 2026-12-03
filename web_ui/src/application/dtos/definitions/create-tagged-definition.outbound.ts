// =============================================================================
// Create Tagged Definition
// =============================================================================

/** CreateTaggedDefinitionOutboundDTO is every definition the chain created, in the order it was created. */
export interface CreateTaggedDefinitionOutboundDTO {
  readonly created: readonly {
    readonly kind: string;
    readonly name: string;
    /** file is the file the service wrote under `resources/`, relative to it. */
    readonly file: string;
  }[];
}
