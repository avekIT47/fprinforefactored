import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { calendarApi } from '@/entities/calendar/api/calendarApi';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import { formatDateRange } from '@/shared/lib/format';
import shared from '@/styles/shared.module.css';

const CURRENT_YEAR = new Date().getFullYear();
const YEARS = [CURRENT_YEAR - 1, CURRENT_YEAR, CURRENT_YEAR + 1];

export const CalendarPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const regionSlug = searchParams.get('region') ?? undefined;
  const [year, setYear] = useState<number>(CURRENT_YEAR);
  const [page, setPage] = useState(1);

  usePageMeta({
    title: `Календарь соревнований ФПР ${year}`,
    description: `Календарь соревнований по пауэрлифтингу на ${year} год: чемпионаты, первенства и кубки России и регионов.`,
    canonicalPath: '/calendar',
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['calendar', year, regionSlug, page],
    queryFn: () => calendarApi.getList({ year, region: regionSlug, page, page_size: 30 }),
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Календарь' }]} />
      <h1>Календарь соревнований</h1>

      <nav className={shared.yearTabs} aria-label="Календарь по годам">
        {YEARS.map((y) => (
          <button
            key={y}
            type="button"
            className={`${shared.yearTab} ${year === y ? shared.yearTabActive : ''}`}
            onClick={() => {
              setYear(y);
              setPage(1);
            }}
          >
            {y}
          </button>
        ))}
        {regionSlug && (
          <Link to="/calendar" className={shared.yearTab}>
            Сбросить фильтр региона ✕
          </Link>
        )}
      </nav>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <>
          {data.items.length > 0 ? (
            <Card padded={false}>
              <div className={shared.tableWrap}>
                <table>
                  <thead>
                    <tr>
                      <th>Даты</th>
                      <th>Соревнование</th>
                      <th>Уровень</th>
                      <th>Дисциплина</th>
                      <th>Место</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((c) => (
                      <tr key={c.id}>
                        <td className={shared.metaCell}>{formatDateRange(c.starts_on, c.ends_on)}</td>
                        <td>{c.title}</td>
                        <td>{c.level ?? '—'}</td>
                        <td>{c.discipline ?? '—'}</td>
                        <td>
                          {c.city ?? ''}
                          {c.region_slug && (
                            <>
                              {c.city ? ', ' : ''}
                              <Link to={`/regions/${c.region_slug}`}>{c.region_name}</Link>
                            </>
                          )}
                          {!c.city && !c.region_slug && '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          ) : (
            <EmptyState
              title={`На ${year} год соревнования пока не опубликованы`}
              hint="Календарь пополняется по мере утверждения положений."
            />
          )}
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default CalendarPage;
