// =============================================================================
// Created Definition
// =============================================================================

/** CreatedDefinitionOutboundDTO is a definition the service wrote, with the version of its configuration after it. */
export interface CreatedDefinitionOutboundDTO {
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
  readonly version: number;
}
