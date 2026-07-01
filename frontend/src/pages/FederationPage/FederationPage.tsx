import React from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { federationsApi } from '@/entities/federation/api/federationsApi';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';

/** Страница отделения: канонический контент живёт на странице региона. */
export const FederationPage: React.FC = () => {
  const { slug = '' } = useParams();
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['federation', slug],
    queryFn: () => federationsApi.getOne(slug),
    enabled: Boolean(slug),
  });

  if (isLoading) return <div className="container"><Spinner /></div>;
  if (isError || !data) {
    return (
      <div className="container">
        <ErrorState title="Отделение не найдено" onRetry={() => refetch()} />
      </div>
    );
  }
  return <Navigate to={`/regions/${data.region_slug}`} replace />;
};

export default FederationPage;
