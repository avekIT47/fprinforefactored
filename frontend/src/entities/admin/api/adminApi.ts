import { api } from '@/shared/api/client';
import type {
  AdminRegionRow,
  AuditLogEntry,
  BranchContact,
  BranchLink,
  BranchPerson,
  CompetitionItem,
  DashboardStats,
  DataStatus,
  DocumentItem,
  FederationBranch,
  FileMeta,
  ImportConflict,
  ImportRun,
  ModerationItem,
  NewsAdminItem,
  Paginated,
  ProtocolItem,
  User,
} from '@/shared/api/types';

export interface BranchPayload {
  official_name?: string;
  short_name?: string | null;
  description?: string | null;
  status?: string;
  data_status?: DataStatus;
}

export interface RegionFilters {
  q?: string;
  data_status?: string;
  has_logo?: boolean;
  has_website?: boolean;
  has_data?: boolean;
  district?: string;
  page?: number;
  page_size?: number;
}

export const adminApi = {
  getDashboard: () => api.get<DashboardStats>('/admin/dashboard'),

  getRegions: (filters: RegionFilters) =>
    api.get<Paginated<AdminRegionRow>>('/admin/regions', { ...filters }),
  getRegion: (id: string) =>
    api.get<AdminRegionRow & { branch: FederationBranch | null }>(`/admin/regions/${id}`),
  updateRegion: (id: string, payload: { data_status?: DataStatus }) =>
    api.patch<AdminRegionRow>(`/admin/regions/${id}`, payload),

  updateBranch: (branchId: string, payload: BranchPayload) =>
    api.patch<FederationBranch>(`/admin/branches/${branchId}`, payload),

  addContact: (branchId: string, payload: Omit<BranchContact, 'id'>) =>
    api.post<BranchContact>(`/admin/branches/${branchId}/contacts`, payload),
  deleteContact: (contactId: string) => api.delete<void>(`/admin/contacts/${contactId}`),

  addLink: (branchId: string, payload: Omit<BranchLink, 'id' | 'is_stale'>) =>
    api.post<BranchLink>(`/admin/branches/${branchId}/links`, payload),
  updateLink: (linkId: string, payload: Partial<Omit<BranchLink, 'id'>>) =>
    api.patch<BranchLink>(`/admin/links/${linkId}`, payload),
  deleteLink: (linkId: string) => api.delete<void>(`/admin/links/${linkId}`),

  addPerson: (branchId: string, payload: Omit<BranchPerson, 'id'>) =>
    api.post<BranchPerson>(`/admin/branches/${branchId}/people`, payload),
  deletePerson: (personId: string) => api.delete<void>(`/admin/people/${personId}`),

  uploadLogo: (branchId: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.postForm<FileMeta>(`/admin/branches/${branchId}/logo`, form);
  },

  // Протоколы
  getProtocols: (params: { year?: number; region?: string; q?: string; page?: number }) =>
    api.get<Paginated<ProtocolItem>>('/admin/protocols', params),
  createProtocol: (payload: Record<string, unknown>) =>
    api.post<ProtocolItem>('/admin/protocols', payload),
  uploadProtocolFile: (protocolId: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.postForm<FileMeta>(`/admin/protocols/${protocolId}/file`, form);
  },
  reindexProtocol: (protocolId: string) =>
    api.post<void>(`/admin/protocols/${protocolId}/reindex`),
  deleteProtocol: (protocolId: string) => api.delete<void>(`/admin/protocols/${protocolId}`),

  // Календарь
  getCompetitions: (params: { year?: number; page?: number }) =>
    api.get<Paginated<CompetitionItem>>('/admin/calendar', params),
  createCompetition: (payload: Record<string, unknown>) =>
    api.post<CompetitionItem>('/admin/calendar', payload),
  deleteCompetition: (id: string) => api.delete<void>(`/admin/calendar/${id}`),

  // Документы
  getDocuments: (params: { category?: string; page?: number }) =>
    api.get<Paginated<DocumentItem>>('/admin/documents', params),
  createDocument: (payload: Record<string, unknown>) =>
    api.post<DocumentItem>('/admin/documents', payload),
  uploadDocumentFile: (documentId: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.postForm<FileMeta>(`/admin/documents/${documentId}/file`, form);
  },
  deleteDocument: (id: string) => api.delete<void>(`/admin/documents/${id}`),

  // Новости
  getNews: (params: { q?: string; page?: number }) =>
    api.get<Paginated<NewsAdminItem>>('/admin/news', params),
  createNews: (payload: Record<string, unknown>) =>
    api.post<NewsAdminItem>('/admin/news', payload),
  updateNews: (id: string, payload: Record<string, unknown>) =>
    api.patch<NewsAdminItem>(`/admin/news/${id}`, payload),
  deleteNews: (id: string) => api.delete<void>(`/admin/news/${id}`),

  // Импорт
  getImportRuns: (page = 1) => api.get<Paginated<ImportRun>>('/imports/runs', { page }),
  startImport: (source: string) => api.post<ImportRun>('/imports/run', { source }),
  getConflicts: (params: { status?: string; page?: number }) =>
    api.get<Paginated<ImportConflict>>('/imports/conflicts', params),
  resolveConflict: (conflictId: string, action: 'accept' | 'reject' | 'merge', mergedValue?: string) =>
    api.post<ImportConflict>(`/imports/conflicts/${conflictId}/resolve`, {
      action,
      merged_value: mergedValue ?? null,
    }),

  // Пользователи
  getUsers: (page = 1) => api.get<Paginated<User>>('/admin/users', { page }),
  createUser: (payload: { email: string; full_name: string; password: string; roles: string[] }) =>
    api.post<User>('/admin/users', payload),
  updateUser: (
    userId: string,
    payload: { full_name?: string; roles?: string[]; region_codes?: string[]; is_active?: boolean; password?: string },
  ) => api.patch<User>(`/admin/users/${userId}`, payload),

  // Модерация
  getModerationQueue: (params: { status?: string; page?: number }) =>
    api.get<Paginated<ModerationItem>>('/admin/moderation', params),
  resolveModeration: (itemId: string, action: 'approve' | 'reject', comment?: string) =>
    api.post<ModerationItem>(`/admin/moderation/${itemId}/resolve`, { action, comment }),

  // Audit log
  getAuditLog: (params: { q?: string; page?: number }) =>
    api.get<Paginated<AuditLogEntry>>('/admin/audit-log', params),
};
