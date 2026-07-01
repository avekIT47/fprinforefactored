import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { searchApi } from '@/entities/search/api/searchApi';
import { SearchBar } from '@/widgets/SearchBar/SearchBar';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import styles from './SearchPage.module.css';

const TYPE_LABELS: Record<string, string> = {
  all: 'Все',
  region: 'Регионы',
  federation: 'Федерации',
  protocol: 'Протоколы',
  competition: 'Соревнования',
  document: 'Документы',
  news: 'Новости',
};

const RESULT_KIND: Record<string, string> = {
  region: 'Регион',
  federation: 'Федерация',
  person: 'Руководитель',
  protocol: 'Протокол',
  competition: 'Соревнование',
  document: 'Документ',
  news: 'Новость',
  contact: 'Контакт',
};

export const SearchPage: React.FC = () => {
  const [params] = useSearchParams();
  const q = params.get('q') ?? '';
  const [type, setType] = useState('all');
  const [page, setPage] = useState(1);

  usePageMeta({
    title: q ? `Поиск: ${q}` : 'Поиск по сайту ФПР',
    noindex: true,
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['search', q, type, page],
    queryFn: ({ signal }) => searchApi.search({ q, type, page, page_size: 20 }, signal),
    enabled: q.trim().length > 0,
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Поиск' }]} />
      <h1>Поиск по сайту</h1>

      <div className={styles.searchWrap}>
        <SearchBar large initialValue={q} />
      </div>

      {q && (
        <nav className={styles.typeTabs} aria-label="Тип результатов">
          {Object.entries(TYPE_LABELS).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`${styles.typeTab} ${type === key ? styles.typeTabActive : ''}`}
              onClick={() => {
                setType(key);
                setPage(1);
              }}
            >
              {label}
            </button>
          ))}
        </nav>
      )}

      {!q && <p className={styles.hint}>Введите запрос: регион, федерация, руководитель, протокол…</p>}
      {isLoading && <Spinner label="Ищем…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <>
          <p className={styles.total}>
            Найдено: {data.total}
            {data.normalized_query !== data.query && (
              <span className={styles.normalized}> · запрос распознан как «{data.normalized_query}»</span>
            )}
          </p>

          {data.results.length > 0 ? (
            <div className={styles.results}>
              {data.results.map((r, i) => (
                <Card key={`${r.url}-${i}`} className={styles.result}>
                  <span className={styles.kind}>{RESULT_KIND[r.type] ?? r.type}</span>
                  <h3 className={styles.resultTitle}>
                    {r.url.startsWith('http') ? (
                      <a href={r.url} target="_blank" rel="noopener noreferrer">{r.title}</a>
                    ) : (
                      <Link to={r.url}>{r.title}</Link>
                    )}
                  </h3>
                  {r.subtitle && <p className={styles.subtitle}>{r.subtitle}</p>}
                  {r.highlights.length > 0 && (
                    <p
                      className={styles.highlights}
                      // Подсветка приходит из API с <mark> — backend экранирует прочий HTML.
                      dangerouslySetInnerHTML={{ __html: r.highlights.join(' … ') }}
                    />
                  )}
                </Card>
              ))}
            </div>
          ) : (
            <EmptyState title="Ничего не найдено" hint="Проверьте запрос — поиск понимает опечатки и сокращения (мск, спб)." />
          )}

          {data.suggestions.length > 0 && (
            <p className={styles.suggestions}>
              Возможно, вы искали:{' '}
              {data.suggestions.map((s, i) => (
                <React.Fragment key={s}>
                  {i > 0 && ', '}
                  <Link to={`/search?q=${encodeURIComponent(s)}`}>{s}</Link>
                </React.Fragment>
              ))}
            </p>
          )}

          <Pagination
            page={data.page}
            pages={Math.max(1, Math.ceil(data.total / data.page_size))}
            onChange={setPage}
          />
        </>
      )}
    </div>
  );
};

export default SearchPage;
