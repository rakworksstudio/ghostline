import { useEffect, useState } from 'react';

export type RouteName = 'landing' | 'playbook' | 'ghost' | 'counter' | 'selfscout' | 'card' | 'notfound';

export interface Route {
  name: RouteName;
  slug?: string;
  map?: string;
  setup?: string;
  query: URLSearchParams;
  path: string;
}

export function parseHash(hash: string): Route {
  const raw = hash.replace(/^#/, '') || '/';
  const [pathPart, queryPart] = raw.split('?');
  const query = new URLSearchParams(queryPart ?? '');
  const parts = pathPart.split('/').filter(Boolean).map((p) => {
    try {
      return decodeURIComponent(p);
    } catch {
      return p;
    }
  });
  const path = '/' + parts.join('/');
  if (parts.length === 0) return { name: 'landing', query, path };
  if (parts[0] === 'playbook' && parts.length === 3) {
    return { name: 'playbook', slug: parts[1], map: parts[2], query, path };
  }
  if (parts[0] === 'ghost' && parts.length === 4) {
    return { name: 'ghost', slug: parts[1], map: parts[2], setup: parts[3], query, path };
  }
  if (parts[0] === 'counter' && parts.length === 3) {
    return { name: 'counter', slug: parts[1], map: parts[2], query, path };
  }
  if (parts[0] === 'card' && parts.length === 3) {
    return { name: 'card', slug: parts[1], map: parts[2], query, path };
  }
  if (parts[0] === 'selfscout' && parts.length === 1) return { name: 'selfscout', query, path };
  return { name: 'notfound', query, path };
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => {
      setRoute(parseHash(window.location.hash));
      window.scrollTo({ top: 0, behavior: 'auto' });
    };
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);
  return route;
}

export function navigate(to: string, opts?: { replace?: boolean }) {
  const target = to.startsWith('#') ? to : `#${to}`;
  if (opts?.replace) {
    window.history.replaceState(null, '', target);
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  } else {
    window.location.hash = target.slice(1);
  }
}

export const paths = {
  landing: () => '#/',
  playbook: (slug: string, map: string) => `#/playbook/${encodeURIComponent(slug)}/${encodeURIComponent(map)}`,
  ghost: (slug: string, map: string, setup: string) =>
    `#/ghost/${encodeURIComponent(slug)}/${encodeURIComponent(map)}/${encodeURIComponent(setup)}`,
  counter: (slug: string, map: string) => `#/counter/${encodeURIComponent(slug)}/${encodeURIComponent(map)}`,
  card: (slug: string, map: string) => `#/card/${encodeURIComponent(slug)}/${encodeURIComponent(map)}`,
  selfscout: () => '#/selfscout',
};
