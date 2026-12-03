import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, onOtherTabWrite } from './client';

export const STALE = Symbol('stale');

export type ResourceState<T> =
  | { kind: 'loading' }
  | { kind: 'error'; error: ApiError }
  | { kind: 'ready'; data: T; etag: string | null };

type Keyed<T> = { key: string; state: ResourceState<T> };

/**
 * Loads a resource and exposes the screen states required on every screen: Loading / Error / ready
 * (Empty is decided by the page) plus the Stale Tab flag.
 * State is keyed by `deps`: when they change, the screen shows Loading until the new response arrives.
 */
export function useResource<T>(loader: () => Promise<{ data: T; etag: string | null }>, deps: unknown[] = []) {
  const depKey = JSON.stringify(deps);
  const [cur, setCur] = useState<Keyed<T>>({ key: depKey, state: { kind: 'loading' } });
  const [stale, setStale] = useState(false);
  const [nonce, setNonce] = useState(0);
  const loaderRef = useRef(loader);
  useEffect(() => { loaderRef.current = loader; });

  useEffect(() => {
    let alive = true;
    loaderRef.current().then(
      r => { if (alive) setCur({ key: depKey, state: { kind: 'ready', ...r } }); },
      e => { if (alive) setCur({ key: depKey, state: { kind: 'error', error: e instanceof ApiError ? e : new ApiError(0, null) } }); },
    );
    return () => { alive = false; };
  }, [depKey, nonce]);

  // Another tab changed data: show the Stale Tab banner on this screen (applies to every screen, read-only ones included).
  useEffect(() => onOtherTabWrite(() => setStale(true)), []);

  /** User-triggered reload (Retry / Reload buttons, after a write). */
  const reload = useCallback(() => {
    setCur({ key: depKey, state: { kind: 'loading' } });
    setStale(false);
    setNonce(n => n + 1);
  }, [depKey]);

  const replace = useCallback((data: T, etag: string | null) => setCur({ key: depKey, state: { kind: 'ready', data, etag } }), [depKey]);

  /** Returns STALE (and shows the Stale Tab banner) instead of throwing on 412; callers must not auto-reload then. */
  const mutate = useCallback(async <R,>(fn: () => Promise<R>): Promise<R | typeof STALE> => {
    try { return await fn(); } catch (e) {
      if (e instanceof ApiError && e.isStale) { setStale(true); return STALE; }
      throw e;
    }
  }, []);

  const state: ResourceState<T> = cur.key === depKey ? cur.state : { kind: 'loading' };
  return { state, reload, replace, stale, setStale, mutate };
}
