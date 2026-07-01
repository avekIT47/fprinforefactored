import { api } from '@/shared/api/client';
import type { Paginated, RegionDetail, RegionListItem, RegionMapItem } from '@/shared/api/types';

export const regionsApi = {
  getMap: (): Promise<RegionMapItem[]> => api.get('/regions/map'),

  getList: (params: {
    district?: string;
    q?: string;
    has_data?: boolean;
    page?: number;
    page_size?: number;
  }): Promise<Paginated<RegionListItem>> => api.get('/regions', params),

  /** Принимает code (RU-MOW) или slug (moskva). */
  getOne: (codeOrSlug: string): Promise<RegionDetail> => api.get(`/regions/${codeOrSlug}`),
};
