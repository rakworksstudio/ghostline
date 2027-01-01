import { useEffect, useState, useCallback } from 'react';
import type {
  GhostPack,
  GeometryPack,
  PackIndex,
  ScoutCard,
  SelfScoutIndex,
  TeamIndex,
} from './types';

/** Packs are served next to index.html; hash routing keeps this base stable. */
export function packUrl(rel: string): string {
  return new URL(`packs/${rel}`, document.baseURI).href;
}

const cache = new Map<string, Promise<unknown>>();

function getJson<T>(rel: string): Promise<T> {
  const hit = cache.get(rel);
  if (hit) return hit as Promise<T>;
  const promise = fetch(packUrl(rel)).then(async (res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status} · ${rel}`);
    return (await res.json()) as T;
  });
  // keep failures out of the cache so a retry can succeed
  promise.catch(() => cache.delete(rel));
  cache.set(rel, promise);
  return promise;
}

export const loadIndex = () => getJson<PackIndex>('index.json');
export const loadGeometry = () => getJson<GeometryPack>('maps_geometry.json');
export const loadSelfScout = () => getJson<SelfScoutIndex>('selfscout.json');
export const loadCard = (slug: string, map: string) =>
  getJson<ScoutCard>(`scout_cards/${slug}/${map}.json`);
export const loadGhost = (slug: string, map: string) => getJson<GhostPack>(`ghost/${slug}/${map}.json`);

export interface AsyncState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => void;
}

/** Small fetch-on-mount hook with a retry handle and no stale writes. */
export function useAsync<T>(loader: () => Promise<T> | null, deps: unknown[]): AsyncState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const reload = useCallback(() => setTick((v) => v + 1), []);

  useEffect(() => {
    let alive = true;
    setData(null);
    setError(null);
    const pending = loader();
    if (!pending) {
      setLoading(false);
      return;
    }
    setLoading(true);
    pending
      .then((value) => {
        if (!alive) return;
        setData(value);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (!alive) return;
        setError(err instanceof Error ? err.message : String(err));
        setData(null);
        setLoading(false);
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { data, error, loading, reload };
}

export function findTeam(index: PackIndex, slug: string): TeamIndex | undefined {
  return index.teams.find((t) => t.slug === slug);
}

/** Teams shown first on the landing page. */
export const FEATURED_SLUGS = ['cloud9-gc', 'cloud9', 'sentinels', 'g2-esports', 'nrg', '100-thieves'];

export function teamRealHabitCount(team: TeamIndex): number {
  let n = 0;
  for (const m of Object.values(team.maps)) {
    if (m.top_setup && m.top_setup.verdict === 'real_habit') n += 1;
  }
  return n;
}

export function teamMapList(team: TeamIndex) {
  return Object.values(team.maps).sort((a, b) => {
    const order = (m: typeof a) => (m.top_setup ? -m.top_setup.frequency : 1);
    return order(a) - order(b) || a.map.localeCompare(b.map);
  });
}
