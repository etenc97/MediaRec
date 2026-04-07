/**
 * API client for MediaRec backend.
 * Base URL is proxied to backend in dev (see vite.config.ts).
 */

const API_BASE = import.meta.env.DEV ? '/api' : '/api';

export type Domain = 'games' | 'movies' | 'tv';

export type RecommendMode = 'popular' | 'hidden_gems';

export interface DomainInfo {
  id: Domain;
  label: string;
}

export interface Item {
  id: string;
  title: string;
  domain: Domain;
  genres: string[];
  tags: string[];
  description: string;
  /** Present on POST /recommend responses */
  reason?: string | null;
}

export interface LikeRequest {
  item_id: string;
  domain: Domain;
}

/** Body shape for POST /recommend (camelCase for backend) */
export interface RecommendRequestBody {
  domain: Domain;
  likedItemIds: string[];
  k?: number;
  mode?: RecommendMode;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string }>('/health'),

  getDomains: () => request<DomainInfo[]>('/domains'),

  searchItems: (domain: Domain, q: string) =>
    request<Item[]>(`/items/search?domain=${encodeURIComponent(domain)}&q=${encodeURIComponent(q)}`),

  like: (body: LikeRequest) =>
    request<{ ok: boolean }>('/profile/like', { method: 'POST', body: JSON.stringify(body) }),

  recommend: (body: RecommendRequestBody) =>
    request<Item[]>('/recommend', {
      method: 'POST',
      body: JSON.stringify({
        domain: body.domain,
        likedItemIds: body.likedItemIds,
        k: body.k ?? 10,
        mode: body.mode ?? 'popular',
      }),
    }),
};
