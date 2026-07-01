import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { documentsApi, DOCUMENT_CATEGORIES } from '@/entities/document/api/documentsApi';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import { formatDate } from '@/shared/lib/format';
import shared from '@/styles/shared.module.css';

export const DocumentsPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const category = params.get('category') ?? '';
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);

  usePageMeta({
    title: category
      ? `${DOCUMENT_CATEGORIES[category] ?? 'Документы'} — документы ФПР`
      : 'Документы ФПР: положения, нормативы, антидопинг',
    description:
      'Официальные документы Федерации пауэрлифтинга России: положения о соревнованиях, разрядные нормативы, антидопинговые материалы.',
    canonicalPath: '/documents',
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['documents', category, q, page],
    queryFn: () =>
      documentsApi.getList({ category: category || undefined, q: q || undefined, page, page_size: 25 }),
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Документы' }]} />
      <h1>Документы</h1>

      <nav className={shared.yearTabs} aria-label="Категории документов">
        <button
          type="button"
          className={`${shared.yearTab} ${!category ? shared.yearTabActive : ''}`}
          onClick={() => setParams({}, { replace: true })}
        >
          Все
        </button>
        {Object.entries(DOCUMENT_CATEGORIES).map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={`${shared.yearTab} ${category === key ? shared.yearTabActive : ''}`}
            onClick={() => setParams({ category: key }, { replace: true })}
          >
            {label}
          </button>
        ))}
      </nav>

      <div className={shared.filters}>
        <input
          type="search"
          className={shared.input}
          placeholder="Название документа…"
          value={q}
          aria-label="Поиск по документам"
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
        />
      </div>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <>
          {data.items.length > 0 ? (
            <div className={shared.listGap}>
              {data.items.map((d) => {
                const href = d.file_url ?? d.external_url;
                return (
                  <Card key={d.id}>
                    <h3 style={{ marginBottom: 4 }}>
                      {href ? (
                        <a href={href} target="_blank" rel="noopener noreferrer">
                          {d.title}
                        </a>
                      ) : (
                        d.title
                      )}
                    </h3>
                    <p className={shared.muted} style={{ margin: 0, fontSize: 14 }}>
                      {DOCUMENT_CATEGORIES[d.category] ?? d.category}
                      {d.published_on ? ` · ${formatDate(d.published_on)}` : ''}
                      {d.description ? ` — ${d.description}` : ''}
                    </p>
                  </Card>
                );
              })}
            </div>
          ) : (
            <EmptyState title="Документы не найдены" hint="Раздел пополняется." />
          )}
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default DocumentsPage;
