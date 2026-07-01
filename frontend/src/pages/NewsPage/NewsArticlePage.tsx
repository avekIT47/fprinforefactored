import React from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { newsApi } from '@/entities/news/api/newsApi';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { usePageMeta } from '@/shared/lib/seo';
import { formatDate } from '@/shared/lib/format';
import shared from '@/styles/shared.module.css';

export const NewsArticlePage: React.FC = () => {
  const { slug = '' } = useParams();
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['news', 'article', slug],
    queryFn: () => newsApi.getOne(slug),
    enabled: Boolean(slug),
  });

  usePageMeta({
    title: data ? data.title : 'Новость | ФПР',
    description: data?.excerpt ?? undefined,
    canonicalPath: data ? `/news/${data.slug}` : undefined,
  });

  if (isLoading) return <div className="container"><Spinner /></div>;
  if (isError || !data) {
    return (
      <div className="container">
        <ErrorState title="Новость не найдена" onRetry={() => refetch()} />
      </div>
    );
  }

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Новости', to: '/news' }, { label: data.title }]} />
      <Card>
        <p className={shared.metaCell}>{formatDate(data.published_at)}</p>
        <h1>{data.title}</h1>
        {/* Тело новости — plain text из админки, переводы строк сохраняются */}
        <div style={{ whiteSpace: 'pre-line' }}>{data.body ?? data.excerpt ?? ''}</div>
      </Card>
    </div>
  );
};

export default NewsArticlePage;
