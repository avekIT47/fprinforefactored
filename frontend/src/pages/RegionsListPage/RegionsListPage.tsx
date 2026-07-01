import React from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { FEDERAL_DISTRICTS } from '@/entities/region/model/types';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { StatusChip } from '@/shared/ui/StatusChip/StatusChip';
import { usePageMeta } from '@/shared/lib/seo';
import styles from './RegionsListPage.module.css';

const FALLBACK_LOGO = '/fpr-logo.webp';

export const RegionsListPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const district = params.get('district') ?? '';
  const q = params.get('q') ?? '';

  usePageMeta({
    title: 'Регионы — региональные отделения ФПР',
    description:
      'Все 89 субъектов Российской Федерации: региональные отделения Федерации пауэрлифтинга России, контакты и сайты.',
    canonicalPath: '/regions',
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['regions', 'list', district, q],
    queryFn: () => regionsApi.getList({ district: district || undefined, q: q || undefined, page_size: 100 }),
  });

  const setFilter = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Регионы' }]} />
      <h1>Регионы России</h1>

      <div className={styles.filters}>
        <input
          type="search"
          className={styles.search}
          placeholder="Название региона…"
          value={q}
          aria-label="Фильтр по названию региона"
          onChange={(e) => setFilter('q', e.target.value)}
        />
        <select
          className={styles.select}
          value={district}
          aria-label="Федеральный округ"
          onChange={(e) => setFilter('district', e.target.value)}
        >
          <option value="">Все федеральные округа</option>
          {FEDERAL_DISTRICTS.map((d) => (
            <option key={d} value={d}>
              {d} ФО
            </option>
          ))}
        </select>
      </div>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <div className={styles.grid}>
          {data.items.map((region) => (
            <Link key={region.id} to={`/regions/${region.slug}`} className={styles.cardLink}>
              <Card className={styles.card}>
                <img
                  src={region.logo_url ?? FALLBACK_LOGO}
                  alt=""
                  className={styles.logo}
                  loading="lazy"
                  onError={(e) => {
                    (e.currentTarget as HTMLImageElement).src = FALLBACK_LOGO;
                  }}
                />
                <div className={styles.cardBody}>
                  <h3 className={styles.cardTitle}>{region.name}</h3>
                  <p className={styles.cardDistrict}>{region.federal_district} ФО</p>
                  <StatusChip status={region.data_status} />
                </div>
              </Card>
            </Link>
          ))}
          {data.items.length === 0 && (
            <p className={styles.empty}>По заданным условиям регионы не найдены.</p>
          )}
        </div>
      )}
    </div>
  );
};

export default RegionsListPage;
