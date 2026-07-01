import { api } from '@/shared/api/client';
import type { DocumentItem, Paginated } from '@/shared/api/types';

export const DOCUMENT_CATEGORIES: Record<string, string> = {
  polozhenie: 'Положения',
  normativy: 'Нормативы',
  antidoping: 'Антидопинг',
  charter: 'Уставные документы',
  other: 'Прочее',
};

export const documentsApi = {
  getList: (params: { category?: string; q?: string; page?: number; page_size?: number }) =>
    api.get<Paginated<DocumentItem>>('/documents', params),
};
