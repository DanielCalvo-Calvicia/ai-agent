// =============================================================================
// OBSERVABLE
// =============================================================================

/** Observable is the only reactive contract core knows; UI bindings subscribe to it. */
export interface Observable<T> {
  /** getState returns the current immutable state. */
  getState(): T;
  /** subscribe registers a listener and returns an unsubscribe function. */
  subscribe(listener: () => void): () => void;
}
