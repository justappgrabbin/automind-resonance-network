import { useSyncExternalStore } from 'react';

type PartialState<T> = Partial<T> | ((state: T) => Partial<T>);
type SetState<T> = (partial: PartialState<T>, replace?: boolean) => void;
type GetState<T> = () => T;
type StateCreator<T> = (set: SetState<T>, get: GetState<T>) => T;

type StoreHook<T> = {
  (): T;
  <U>(selector: (state: T) => U): U;
  getState: GetState<T>;
  setState: SetState<T>;
  subscribe: (listener: (state: T, previousState: T) => void) => () => void;
};

export function create<T>(initializer: StateCreator<T>): StoreHook<T> {
  let state: T;
  const listeners = new Set<(state: T, previousState: T) => void>();

  const getState: GetState<T> = () => state;
  const setState: SetState<T> = (partial, replace = false) => {
    const previous = state;
    const nextPartial = typeof partial === 'function' ? (partial as (state: T) => Partial<T>)(state) : partial;
    state = replace ? (nextPartial as T) : ({ ...state, ...nextPartial } as T);
    listeners.forEach((listener) => listener(state, previous));
  };

  state = initializer(setState, getState);

  const subscribe = (listener: (state: T, previousState: T) => void) => {
    listeners.add(listener);
    return () => listeners.delete(listener);
  };

  function useStore<U>(selector?: (state: T) => U): T | U {
    const selected = useSyncExternalStore(
      (notify) => subscribe(() => notify()),
      () => selector ? selector(state) : state,
      () => selector ? selector(state) : state,
    );
    return selected;
  }

  const hook = useStore as StoreHook<T>;
  hook.getState = getState;
  hook.setState = setState;
  hook.subscribe = subscribe;
  return hook;
}
