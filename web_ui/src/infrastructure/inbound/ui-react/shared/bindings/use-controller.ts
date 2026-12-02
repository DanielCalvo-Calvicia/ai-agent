import { useSyncExternalStore } from 'react';
import type { Observable } from '@/domain/base/observable';

/** useController subscribes a component to the state of a framework-neutral controller. */
export function useController<T>(controller: Observable<T>): T {
  return useSyncExternalStore(
    (listener) => controller.subscribe(listener),
    () => controller.getState(),
    () => controller.getState(),
  );
}
