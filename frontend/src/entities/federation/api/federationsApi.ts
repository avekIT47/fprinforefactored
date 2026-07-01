import { api } from '@/shared/api/client';
import type { FederationBranch, Paginated } from '@/shared/api/types';

export interface FederationListItem {
  id: string;
  slug: string;
  official_name: string;
  short_name: string | null;
  region_name: string;
  region_slug: string;
  federal_district: string;
  data_status: string;
  logo_thumb_url: string | null;
  website: string | null;
}

export const federationsApi = {
  getList: (params: { district?: string; q?: string; page?: number; page_size?: number }) =>
    api.get<Paginated<FederationListItem>>('/federations', params),
  getOne: (slug: string) =>
    api.get<FederationBranch & { region_name: string; region_slug: string }>(`/federations/${slug}`),
};
