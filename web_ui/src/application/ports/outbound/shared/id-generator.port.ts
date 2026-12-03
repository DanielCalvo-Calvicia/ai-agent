// =============================================================================
// ID GENERATOR PORT
// =============================================================================

/** IdGeneratorPort gives new unique ids to the core, which may not make them itself. */
export interface IdGeneratorPort {
  /** newId returns a new unique id: letters, digits and hyphens. */
  newId(): string;
}
