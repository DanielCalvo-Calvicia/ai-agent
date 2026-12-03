import type { Observable } from './observable';

// =============================================================================
// OBSERVABLE STORE
// =============================================================================

/**
 * ObservableStore holds one state value and notifies listeners when it is replaced.
 * Screen services extend it instead of repeating the listener bookkeeping.
 */
export class ObservableStore<T> implements Observable<T> {
  private state: T;
  private readonly listeners = new Set<() => void>();

  constructor(initial: T) {
    this.state = initial;
  }

  getState(): T {
    return this.state;
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /** setState replaces the state with next (a new object) and notifies every listener. */
  protected setState(next: T): void {
    this.state = next;
    this.listeners.forEach((listener) => listener());
  }
}
