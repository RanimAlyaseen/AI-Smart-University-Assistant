import { useEffect, useSyncExternalStore } from 'react';

/** PR-13: show the synthetic-data banner whenever any synthetic reference has been displayed. */
let syntheticSeen = false;
const subs = new Set<() => void>();
function markSynthetic() { if (!syntheticSeen) { syntheticSeen = true; subs.forEach(f => f()); } }
export const useSyntheticSeen = () => useSyncExternalStore(f => { subs.add(f); return () => { subs.delete(f); }; }, () => syntheticSeen);
export function useMarkSynthetic(flag: boolean | undefined) { useEffect(() => { if (flag) markSynthetic(); }, [flag]); }
