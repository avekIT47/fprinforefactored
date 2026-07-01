import { api } from '@/shared/api/client';
import type { NewsItem, Paginated, UpdateItem } from '@/shared/api/types';

export const newsApi = {
  getList: (params: { page?: number; page_size?: number }) =>
    api.get<Paginated<NewsItem>>('/news', params),
  getOne: (slug: string) => api.get<NewsItem>(`/news/${slug}`),
  getLatestUpdates: () => api.get<UpdateItem[]>('/updates/latest'),
};
