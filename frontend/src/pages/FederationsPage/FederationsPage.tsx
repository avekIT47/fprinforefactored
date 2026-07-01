import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { federationsApi } from '@/entities/federation/api/federationsApi';
import { FEDERAL_DISTRICTS } from '@/entities/region/model/types';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import shared from '@/styles/shared.module.css';

const FALLBACK_LOGO = '/fpr-logo.webp';

export const FederationsPage: React.FC = () => {
  const [district, setDistrict] = useState('');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);

  usePageMeta({
    title: 'Региональные федерации — отделения ФПР',
    description:
      'Список региональных отделений Федерации пауэрлифтинга России: официальные названия, сайты, контакты.',
    canonicalPath: '/federations',
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['federations', district, q, page],
    queryFn: () =>
      federationsApi.getList({ district: district || undefined, q: q || undefined, page, page_size: 24 }),
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Федерации' }]} />
      <h1>Региональные федерации</h1>

      <div className={shared.filters}>
        <input
          type="search"
          className={shared.input}
          placeholder="Название федерации или региона…"
          value={q}
          aria-label="Поиск федерации"
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
        />
        <select
          className={shared.select}
          value={district}
          aria-label="Федеральный округ"
          onChange={(e) => {
            setDistrict(e.target.value);
            setPage(1);
          }}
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
        <>
          <div className={shared.listGap}>
            {data.items.map((f) => (
              <Card key={f.id} style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
                <img
                  src={f.logo_thumb_url ?? FALLBACK_LOGO}
                  alt=""
                  width={48}
                  height={48}
                  style={{ objectFit: 'contain', borderRadius: 6, border: '1px solid var(--color-border)' }}
                  loading="lazy"
                  onError={(e) => {
                    (e.currentTarget as HTMLImageElement).src = FALLBACK_LOGO;
                  }}
                />
                <div style={{ minWidth: 0 }}>
                  <h3 style={{ marginBottom: 4 }}>
                    <Link to={`/federations/${f.slug}`}>{f.official_name}</Link>
                  </h3>
                  <p className={shared.muted} style={{ margin: 0, fontSize: 14 }}>
                    <Link to={`/regions/${f.region_slug}`}>{f.region_name}</Link> · {f.federal_district} ФО
                    {f.website && (
                      <>
                        {' · '}
                        <a href={f.website} target="_blank" rel="noopener noreferrer">
                          сайт
                        </a>
                      </>
                    )}
                  </p>
                </div>
              </Card>
            ))}
            {data.items.length === 0 && <p className={shared.muted}>Федерации не найдены.</p>}
          </div>
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default FederationsPage;
