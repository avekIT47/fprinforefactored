import React, { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { protocolsApi } from '@/entities/protocol/api/protocolsApi';
import { Breadcrumbs, type Crumb } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import { formatDate } from '@/shared/lib/format';
import shared from '@/styles/shared.module.css';

export const ProtocolsPage: React.FC = () => {
  const { year: yearParam } = useParams();
  const [searchParams] = useSearchParams();
  const regionSlug = searchParams.get('region') ?? undefined;
  const year = yearParam ? Number(yearParam) : undefined;
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);

  usePageMeta({
    title: year ? `Протоколы соревнований ФПР ${year}` : 'Протоколы соревнований ФПР',
    description: year
      ? `Протоколы соревнований по пауэрлифтингу за ${year} год: результаты чемпионатов и первенств России и регионов.`
      : 'Протоколы соревнований Федерации пауэрлифтинга России по годам, регионам и дисциплинам.',
    canonicalPath: year ? `/protocols/${year}` : '/protocols',
  });

  const yearsQuery = useQuery({ queryKey: ['protocols', 'years'], queryFn: protocolsApi.getYears });
  const listQuery = useQuery({
    queryKey: ['protocols', year, regionSlug, q, page],
    queryFn: () =>
      protocolsApi.getList({ year, region: regionSlug, q: q || undefined, page, page_size: 25 }),
  });

  const crumbs: Crumb[] = year
    ? [{ label: 'Протоколы', to: '/protocols' }, { label: String(year) }]
    : [{ label: 'Протоколы' }];

  return (
    <div className="container">
      <Breadcrumbs items={crumbs} />
      <h1>{year ? `Протоколы ${year} года` : 'Протоколы соревнований'}</h1>

      {yearsQuery.data && yearsQuery.data.length > 0 && (
        <nav className={shared.yearTabs} aria-label="Протоколы по годам">
          <Link to="/protocols" className={`${shared.yearTab} ${!year ? shared.yearTabActive : ''}`}>
            Все годы
          </Link>
          {yearsQuery.data.map((y) => (
            <Link
              key={y.year}
              to={`/protocols/${y.year}`}
              className={`${shared.yearTab} ${year === y.year ? shared.yearTabActive : ''}`}
            >
              {y.year} ({y.count})
            </Link>
          ))}
        </nav>
      )}

      <div className={shared.filters}>
        <input
          type="search"
          className={shared.input}
          placeholder="Название, дисциплина, регион…"
          value={q}
          aria-label="Поиск по протоколам"
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
        />
        {regionSlug && (
          <Link to={year ? `/protocols/${year}` : '/protocols'} className={shared.yearTab}>
            Сбросить фильтр региона ✕
          </Link>
        )}
      </div>

      {listQuery.isLoading && <Spinner />}
      {listQuery.isError && <ErrorState onRetry={() => listQuery.refetch()} />}

      {listQuery.data && (
        <>
          {listQuery.data.items.length > 0 ? (
            <Card padded={false}>
              <div className={shared.tableWrap}>
                <table>
                  <thead>
                    <tr>
                      <th>Протокол</th>
                      <th>Год</th>
                      <th>Дисциплина</th>
                      <th>Регион</th>
                      <th>Добавлен</th>
                    </tr>
                  </thead>
                  <tbody>
                    {listQuery.data.items.map((p) => {
                      const href = p.file_url ?? p.external_url;
                      return (
                        <tr key={p.id}>
                          <td>
                            {href ? (
                              <a href={href} target="_blank" rel="noopener noreferrer">
                                {p.title}
                              </a>
                            ) : (
                              p.title
                            )}
                          </td>
                          <td>{p.year}</td>
                          <td>{p.discipline ?? '—'}</td>
                          <td>
                            {p.region_slug ? (
                              <Link to={`/regions/${p.region_slug}`}>{p.region_name}</Link>
                            ) : (
                              p.region_name ?? 'Россия'
                            )}
                          </td>
                          <td className={shared.metaCell}>{formatDate(p.created_at)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Card>
          ) : (
            <EmptyState
              title="Протоколы не найдены"
              hint="Попробуйте изменить год или условия поиска."
            />
          )}
          <Pagination page={listQuery.data.page} pages={listQuery.data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default ProtocolsPage;
