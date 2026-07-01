import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { FEDERAL_DISTRICTS } from '@/entities/region/model/types';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { StatusChip } from '@/shared/ui/StatusChip/StatusChip';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import type { DataStatus } from '@/shared/api/types';
import styles from './admin.module.css';

export const AdminRegionsPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const [page, setPage] = useState(1);

  const filters = {
    q: params.get('q') ?? '',
    data_status: params.get('data_status') ?? '',
    has_logo: params.get('has_logo'),
    has_website: params.get('has_website'),
    district: params.get('district') ?? '',
  };

  const setFilter = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
    setPage(1);
  };

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin', 'regions', filters, page],
    queryFn: () =>
      adminApi.getRegions({
        q: filters.q || undefined,
        data_status: filters.data_status || undefined,
        has_logo: filters.has_logo === null ? undefined : filters.has_logo === 'true',
        has_website: filters.has_website === null ? undefined : filters.has_website === 'true',
        district: filters.district || undefined,
        page,
        page_size: 30,
      }),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Регионы</h1>

      <div className={styles.toolbar}>
        <input
          type="search"
          className={styles.input}
          placeholder="Поиск региона…"
          value={filters.q}
          aria-label="Поиск региона"
          onChange={(e) => setFilter('q', e.target.value)}
          style={{ flex: 1, minWidth: 200 }}
        />
        <select
          className={styles.select}
          value={filters.data_status}
          aria-label="Статус данных"
          onChange={(e) => setFilter('data_status', e.target.value)}
        >
          <option value="">Любой статус</option>
          <option value="confirmed">Подтверждено</option>
          <option value="needs_review">Требует проверки</option>
          <option value="missing">Нет данных</option>
        </select>
        <select
          className={styles.select}
          value={filters.has_logo ?? ''}
          aria-label="Логотип"
          onChange={(e) => setFilter('has_logo', e.target.value)}
        >
          <option value="">Логотип: любой</option>
          <option value="true">Есть логотип</option>
          <option value="false">Нет логотипа</option>
        </select>
        <select
          className={styles.select}
          value={filters.has_website ?? ''}
          aria-label="Сайт"
          onChange={(e) => setFilter('has_website', e.target.value)}
        >
          <option value="">Сайт: любой</option>
          <option value="true">Есть сайт</option>
          <option value="false">Нет сайта</option>
        </select>
        <select
          className={styles.select}
          value={filters.district}
          aria-label="Федеральный округ"
          onChange={(e) => setFilter('district', e.target.value)}
        >
          <option value="">Все округа</option>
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
          <Card padded={false}>
            <table>
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Регион</th>
                  <th>Округ</th>
                  <th>Статус</th>
                  <th>Логотип</th>
                  <th>Сайт</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontFamily: 'monospace', fontSize: 13 }}>{r.code}</td>
                    <td>
                      <Link to={`/admin/regions/${r.id}`}>{r.name}</Link>
                    </td>
                    <td>{r.federal_district}</td>
                    <td>
                      <StatusChip status={r.data_status as DataStatus} />
                    </td>
                    <td>{r.has_logo ? '✓' : '—'}</td>
                    <td>{r.has_website ? '✓' : '—'}</td>
                    <td>
                      <Link to={`/admin/regions/${r.id}`}>Редактировать</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <Pagination page={data.page} pages={data.pages} onChange={setPage} />
        </>
      )}
    </div>
  );
};

export default AdminRegionsPage;
