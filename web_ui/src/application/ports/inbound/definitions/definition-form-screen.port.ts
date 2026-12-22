import type { JsonValue } from '../../../../domain/base/json-value';
import type { Observable } from '../../../../domain/base/observable';
import type { DefinitionFormStateOutboundDTO } from '../../../dtos/definitions/definition-form-state.outbound';

// =============================================================================
// DEFINITION FORM SCREEN PORT
// =============================================================================

/** DefinitionFormScreenPort is what the form of a new tagged version calls and watches. */
export interface DefinitionFormScreenPort extends Observable<DefinitionFormStateOutboundDTO> {
  /** open reads a definition of a pack and what uses it, and proposes the next free tag. */
  open(pack: string, kind: string, name: string): Promise<void>;
  /** setDraft replaces the content the new version is made from (the form builds it from the original). */
  setDraft(content: JsonValue): void;
  /** close forgets the definition that was open. */
  close(): void;
  setTag(text: string): void;
  setWithChain(value: boolean): void;
  save(): Promise<void>;
  /** remove removes a tagged version made on the page. */
  remove(pack: string, kind: string, name: string): Promise<void>;
}
