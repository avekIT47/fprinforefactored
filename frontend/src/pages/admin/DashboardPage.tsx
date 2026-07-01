import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { formatDateTime } from '@/shared/lib/format';
import styles from './admin.module.css';

const RUN_STATUS: Record<string, string> = {
  pending: 'В очереди',
  running: 'Выполняется',
  finished: 'Завершён',
  failed: 'Ошибка',
};

export const DashboardPage: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin', 'dashboard'],
    queryFn: adminApi.getDashboard,
  });

  if (isLoading) return <Spinner />;
  if (isError || !data) return <ErrorState onRetry={() => refetch()} />;

  const stats = [
    { label: 'Регионов всего', value: data.regions_total, to: '/admin/regions' },
    { label: 'Подтверждённые данные', value: data.regions_confirmed, to: '/admin/regions?data_status=confirmed' },
    { label: 'Требуют проверки', value: data.regions_needs_review, to: '/admin/regions?data_status=needs_review' },
    { label: 'Без данных', value: data.regions_missing, to: '/admin/regions?data_status=missing' },
    { label: 'С логотипом', value: data.regions_with_logo, to: '/admin/regions?has_logo=true' },
    { label: 'Протоколов', value: data.protocols_total, to: '/admin/protocols' },
    { label: 'Документов', value: data.documents_total, to: '/admin/documents' },
    { label: 'Соревнований', value: data.competitions_total, to: '/admin/calendar' },
    { label: 'Открытых конфликтов', value: data.open_conflicts, to: '/admin/imports' },
    { label: 'Ожидают модерации', value: data.pending_moderation, to: '/admin/moderation' },
  ];

  return (
    <div>
      <h1 className={styles.pageTitle}>Дашборд</h1>
      <div className={styles.statsGrid}>
        {stats.map((s) => (
          <Link key={s.label} to={s.to} style={{ textDecoration: 'none' }}>
            <div className={styles.statCard}>
              <div className={styles.statValue}>{s.value}</div>
              <div className={styles.statLabel}>{s.label}</div>
            </div>
          </Link>
        ))}
      </div>

      <Card>
        <h2>Последние импорты</h2>
        {data.last_import_runs.length === 0 ? (
          <p className={styles.statLabel}>Импорты ещё не запускались.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Источник</th>
                <th>Статус</th>
                <th>Запущен</th>
                <th>Новых</th>
                <th>Конфликтов</th>
              </tr>
            </thead>
            <tbody>
              {data.last_import_runs.map((run) => (
                <tr key={run.id}>
                  <td>{run.source}</td>
                  <td>{RUN_STATUS[run.status] ?? run.status}</td>
                  <td>{formatDateTime(run.started_at)}</td>
                  <td>{run.stats.new}</td>
                  <td>{run.stats.conflicts}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
};

export default DashboardPage;
