import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { formatDateTime } from '@/shared/lib/format';
import styles from './admin.module.css';

export const AdminAuditLogPage: React.FC = () => {
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin', 'audit', q, page],
    queryFn: () => adminApi.getAuditLog({ q: q || undefined, page }),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Журнал действий</h1>

      <div className={styles.toolbar}>
        <input
          type="search"
          className={styles.input}
          placeholder="Фильтр: действие, email, сущность…"
          value={q}
          aria-label="Фильтр журнала"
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
                  <th>Когда</th>
                  <th>Кто</th>
                  <th>Действие</th>
                  <th>Сущность</th>
                  <th>Детали</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((entry) => (
                  <tr key={entry.id}>
                    <td style={{ whiteSpace: 'nowrap' }}>{formatDateTime(entry.created_at)}</td>
                    <td>{entry.user_email ?? 'система'}</td>
                    <td>{entry.action}</td>
                    <td>
                      {entry.entity_type}
                      {entry.entity_id ? ` · ${entry.entity_id.slice(0, 8)}` : ''}
                    </td>
                    <td style={{ fontSize: 12, maxWidth: 360, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {entry.payload ? JSON.stringify(entry.payload) : ''}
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

export default AdminAuditLogPage;
