export type {
  RegionMapItem,
  RegionListItem,
  RegionDetail,
  DataStatus,
  RegionType,
  FederationBranch,
  BranchContact,
  BranchLink,
  BranchPerson,
} from '@/shared/api/types';

export const FEDERAL_DISTRICTS = [
  'Центральный',
  'Северо-Западный',
  'Южный',
  'Северо-Кавказский',
  'Приволжский',
  'Уральский',
  'Сибирский',
  'Дальневосточный',
] as const;

export type FederalDistrict = (typeof FEDERAL_DISTRICTS)[number];
