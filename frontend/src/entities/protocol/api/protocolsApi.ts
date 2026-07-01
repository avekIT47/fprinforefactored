import { api } from '@/shared/api/client';
import type { Paginated, ProtocolItem } from '@/shared/api/types';

export const protocolsApi = {
  getList: (params: {
    year?: number;
    region?: string;
    discipline?: string;
    q?: string;
    page?: number;
    page_size?: number;
  }): Promise<Paginated<ProtocolItem>> => api.get('/protocols', params),

  getYears: (): Promise<{ year: number; count: number }[]> => api.get('/protocols/years'),
};
