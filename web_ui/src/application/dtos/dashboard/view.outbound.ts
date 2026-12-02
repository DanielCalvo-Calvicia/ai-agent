import type { JsonValue } from '../../../domain/base/json-value';

// =============================================================================
// View
// =============================================================================

/** ViewOutboundDTO is what a view of the service holds. The content is shown as the service gave it. */
export interface ViewOutboundDTO {
  readonly view: string;
  readonly content: JsonValue;
}
