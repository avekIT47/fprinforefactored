import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { formatDateTime } from '@/shared/lib/format';
import styles from './admin.module.css';

export const AdminModerationPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState('pending');

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin', 'moderation', status],
    queryFn: () => adminApi.getModerationQueue({ status: status || undefined }),
  });

  const resolve = useMutation({
    mutationFn: ({ id, action }: { id: string; action: 'approve' | 'reject' }) =>
      adminApi.resolveModeration(id, action),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'moderation'] }),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Очередь модерации</h1>

      <div className={styles.toolbar}>
        <select
          className={styles.select}
          value={status}
          aria-label="Статус"
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="pending">Ожидают</option>
          <option value="approved">Одобренные</option>
          <option value="rejected">Отклонённые</option>
          <option value="">Все</option>
        </select>
      </div>

      {isLoading && <Spinner />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && data.items.length === 0 && (
        <Card>
          <p className={styles.statLabel}>Очередь пуста.</p>
        </Card>
      )}

      {data?.items.map((item) => (
        <Card key={item.id} className={styles.sectionCard}>
          <p style={{ margin: '0 0 8px' }}>
            <strong>
              {item.action} · {item.entity_type}
            </strong>
            <span className={styles.statLabel}>
              {' '}
              · {item.author_email ?? 'аноним'} · {formatDateTime(item.created_at)}
            </span>
          </p>
          <pre
            style={{
              background: 'var(--color-bg)',
              padding: 12,
              borderRadius: 6,
              fontSize: 13,
              overflowX: 'auto',
            }}
          >
            {JSON.stringify(item.payload, null, 2)}
          </pre>
          {item.status === 'pending' ? (
            <div className={styles.rowActions}>
              <Button size="sm" onClick={() => resolve.mutate({ id: item.id, action: 'approve' })}>
                Одобрить
              </Button>
              <Button
                size="sm"
                variant="danger"
                onClick={() => resolve.mutate({ id: item.id, action: 'reject' })}
              >
                Отклонить
              </Button>
            </div>
          ) : (
            <p className={styles.statLabel}>Статус: {item.status}</p>
          )}
        </Card>
      ))}
    </div>
  );
};

export default AdminModerationPage;
