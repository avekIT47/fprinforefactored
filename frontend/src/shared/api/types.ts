/** Контракт REST API /api/v1 — единый источник типов DTO. */

export type DataStatus = 'confirmed' | 'needs_review' | 'missing';
export type BranchStatus = 'active' | 'inactive' | 'unknown';
export type RegionType = 'city' | 'oblast' | 'republic' | 'krai' | 'autonomous_area' | 'autonomous_okrug';

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface RegionMapItem {
  code: string;
  slug: string;
  name: string;
  federal_district: string;
  has_data: boolean;
  data_status: DataStatus;
  map_path_id: string | null;
}

export interface RegionListItem {
  id: string;
  code: string;
  slug: string;
  name: string;
  type: RegionType;
  federal_district: string;
  has_data: boolean;
  data_status: DataStatus;
  logo_url: string | null;
  branch_name: string | null;
}

export interface BranchContact {
  id: string;
  kind: 'email' | 'phone' | 'address' | 'other';
  value: string;
  label: string | null;
  is_primary: boolean;
}

export interface BranchLink {
  id: string;
  kind: 'website' | 'vk' | 'telegram' | 'instagram' | 'youtube' | 'other';
  url: string;
  title: string | null;
  is_primary: boolean;
  is_stale: boolean;
}

export interface BranchPerson {
  id: string;
  full_name: string;
  role: string;
  email: string | null;
  phone: string | null;
}

export interface FederationBranch {
  id: string;
  official_name: string;
  short_name: string | null;
  slug: string;
  description: string | null;
  status: BranchStatus;
  data_status: DataStatus;
  last_verified_at: string | null;
  logo_url: string | null;
  logo_thumb_url: string | null;
  contacts: BranchContact[];
  links: BranchLink[];
  people: BranchPerson[];
}

export interface CompetitionItem {
  id: string;
  title: string;
  discipline: string | null;
  level: string | null;
  city: string | null;
  region_name: string | null;
  region_slug: string | null;
  starts_on: string;
  ends_on: string | null;
}

export interface ProtocolItem {
  id: string;
  title: string;
  year: number;
  discipline: string | null;
  competition_type: string | null;
  region_name: string | null;
  region_slug: string | null;
  file_url: string | null;
  external_url: string | null;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  title: string;
  category: string;
  description: string | null;
  file_url: string | null;
  external_url: string | null;
  published_on: string | null;
}

export interface NewsItem {
  id: string;
  slug: string;
  title: string;
  excerpt: string | null;
  body: string | null;
  published_at: string;
}

export interface NewsAdminItem extends NewsItem {
  is_published: boolean;
  created_at: string;
}

export interface RegionDetail {
  id: string;
  code: string;
  slug: string;
  name: string;
  type: RegionType;
  federal_district: string;
  has_data: boolean;
  data_status: DataStatus;
  updated_at: string;
  branch: FederationBranch | null;
  upcoming_competitions: CompetitionItem[];
  latest_protocols: ProtocolItem[];
  documents: DocumentItem[];
  district_neighbours: { slug: string; name: string }[];
}

export interface SearchResult {
  type: 'region' | 'federation' | 'person' | 'protocol' | 'competition' | 'document' | 'news' | 'contact';
  title: string;
  subtitle: string | null;
  url: string;
  score: number;
  highlights: string[];
}

export interface SearchResponse {
  query: string;
  normalized_query: string;
  total: number;
  page: number;
  page_size: number;
  results: SearchResult[];
  suggestions: string[];
}

export interface UpdateItem {
  kind: 'protocol' | 'competition' | 'news' | 'region';
  title: string;
  url: string;
  date: string;
}

export type UserRole = 'administrator' | 'region_editor' | 'moderator';

export interface User {
  id: string;
  email: string;
  full_name: string;
  roles: UserRole[];
  region_codes: string[];
  is_active: boolean;
  created_at?: string;
}

export interface DashboardStats {
  regions_total: number;
  regions_confirmed: number;
  regions_needs_review: number;
  regions_missing: number;
  regions_with_logo: number;
  protocols_total: number;
  documents_total: number;
  competitions_total: number;
  last_import_runs: ImportRun[];
  open_conflicts: number;
  pending_moderation: number;
}

export interface ImportRun {
  id: string;
  source: string;
  status: 'pending' | 'running' | 'finished' | 'failed';
  started_at: string;
  finished_at: string | null;
  stats: { new: number; unchanged: number; conflicts: number; errors: number };
  error: string | null;
}

export interface ImportConflict {
  id: string;
  run_id: string;
  entity_type: string;
  entity_label: string;
  field: string;
  current_value: string | null;
  new_value: string | null;
  source_url: string | null;
  imported_at: string;
  status: 'open' | 'accepted' | 'rejected' | 'merged';
}

export interface AuditLogEntry {
  id: string;
  user_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  payload: Record<string, unknown> | null;
  created_at: string;
}

export interface ModerationItem {
  id: string;
  entity_type: string;
  entity_id: string;
  action: string;
  payload: Record<string, unknown>;
  status: 'pending' | 'approved' | 'rejected';
  author_email: string | null;
  created_at: string;
}

export interface AdminRegionRow {
  id: string;
  code: string;
  slug: string;
  name: string;
  federal_district: string;
  data_status: DataStatus;
  has_data: boolean;
  has_logo: boolean;
  has_website: boolean;
  branch_id: string | null;
  branch_name: string | null;
  updated_at: string;
}

export interface FileMeta {
  id: string;
  filename: string;
  content_type: string;
  size: number;
  url: string;
  thumb_url: string | null;
  created_at: string;
}
