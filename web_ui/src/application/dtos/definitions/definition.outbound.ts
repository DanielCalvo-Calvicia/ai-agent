import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// Definition
// =============================================================================

/** DefinitionOutboundDTO is a definition as the service stores it: a JSON object, or the text of a prompt. */
export interface DefinitionOutboundDTO {
  readonly pack: string;
  readonly kind: string;
  readonly name: string;
  readonly content: JsonValue;
}
