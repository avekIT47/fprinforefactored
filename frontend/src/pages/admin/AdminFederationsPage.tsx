import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { StatusChip } from '@/shared/ui/StatusChip/StatusChip';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import type { DataStatus } from '@/shared/api/types';
import styles from './admin.module.css';

/** Федерации редактируются через карточку региона — здесь сводный список отделений. */
export const AdminFederationsPage: React.FC = () => {
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin', 'federations', q, page],
    queryFn: () => adminApi.getRegions({ q: q || undefined, page, page_size: 30 }),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Федерации (отделения)</h1>

      <div className={styles.toolbar}>
        <input
          type="search"
          className={styles.input}
          placeholder="Поиск отделения…"
          value={q}
          aria-label="Поиск отделения"
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
          style={{ flex: 1 }}
        />
      </div>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <>
          <Card padded={false}>
            <table>
              <thead>
                <tr>
                  <th>Отделение</th>
                  <th>Регион</th>
                  <th>Статус данных</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((r) => (
                  <tr key={r.id}>
                    <td>{r.branch_name ?? '—'}</td>
                    <td>{r.name}</td>
                    <td>
                      <StatusChip status={r.data_status as DataStatus} />
                    </td>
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

export default AdminFederationsPage;
