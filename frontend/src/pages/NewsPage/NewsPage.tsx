import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { newsApi } from '@/entities/news/api/newsApi';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { usePageMeta } from '@/shared/lib/seo';
import { formatDate } from '@/shared/lib/format';
import shared from '@/styles/shared.module.css';

export const NewsPage: React.FC = () => {
  const [page, setPage] = useState(1);

  usePageMeta({
    title: 'Новости ФПР',
    description: 'Новости Федерации пауэрлифтинга России и региональных отделений.',
    canonicalPath: '/news',
  });

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['news', page],
    queryFn: () => newsApi.getList({ page, page_size: 15 }),
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Новости' }]} />
      <h1>Новости</h1>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <>
          {data.items.length > 0 ? (
            <div className={shared.listGap}>
              {data.items.map((n) => (
                <Card key={n.id}>
                  <p className={shared.metaCell} style={{ marginBottom: 6 }}>
                    {formatDate(n.published_at)}
                  </p>
                  <h3 style={{ marginBottom: 6 }}>
                    <Link to={`/news/${n.slug}`}>{n.title}</Link>
                  </h3>
                  {n.excerpt && (
                    <p className={shared.muted} style={{ margin: 0 }}>
                      {n.excerpt}
                    </p>
                  )}
                </Card>
              ))}
            </div>
          ) : (
            <EmptyState title="Новостей пока нет" />
          )}
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default NewsPage;
