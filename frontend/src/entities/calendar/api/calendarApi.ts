import { api } from '@/shared/api/client';
import type { CompetitionItem, Paginated } from '@/shared/api/types';

export const calendarApi = {
  getList: (params: {
    year?: number;
    region?: string;
    upcoming?: boolean;
    page?: number;
    page_size?: number;
  }): Promise<Paginated<CompetitionItem>> => api.get('/calendar', params),
};
