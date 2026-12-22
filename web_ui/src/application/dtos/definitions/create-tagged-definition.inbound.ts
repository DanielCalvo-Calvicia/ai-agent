import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Create Tagged Definition
// =============================================================================

/** CreateTaggedDefinitionInboundDTO says which definition to copy, the tag the user typed, and whether to copy what uses it too. */
export interface CreateTaggedDefinitionInboundDTO {
  /** pack is the pack the definition lives in (ignored for a `price_list`, which belongs to no pack). */
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
  readonly tag: string;
  readonly withChain: boolean;
  /** content is what the user edited of the definition itself; without it the stored content is copied. What uses it is always copied from what is stored. */
  readonly content?: JsonValue;
}
