import { api } from '@/shared/api/client';
import type { SearchResponse } from '@/shared/api/types';

export const searchApi = {
  search: (params: { q: string; type?: string; page?: number; page_size?: number }, signal?: AbortSignal) =>
    api.get<SearchResponse>('/search', params, signal),
  suggest: (q: string, signal?: AbortSignal) =>
    api.get<{ suggestions: string[] }>('/search/suggest', { q }, signal),
};
