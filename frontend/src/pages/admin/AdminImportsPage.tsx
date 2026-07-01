import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { formatDateTime } from '@/shared/lib/format';
import styles from './admin.module.css';

const SOURCES = [
  { value: 'fpr_info_full', label: 'fpr-info.ru — полный обход' },
  { value: 'fpr_info_federations', label: 'fpr-info.ru — федерации (/federac.htm)' },
  { value: 'fpr_info_sites', label: 'fpr-info.ru — сайты (/saity.htm)' },
  { value: 'fpr_info_calendar', label: 'fpr-info.ru — календарь (/kalendar.htm)' },
  { value: 'fpr_info_protocols', label: 'fpr-info.ru — протоколы (/protokol.htm)' },
  { value: 'logos_seed', label: 'Логотипы из data/logo_refactored' },
];

const RUN_STATUS: Record<string, string> = {
  pending: 'В очереди',
  running: 'Выполняется',
  finished: 'Завершён',
  failed: 'Ошибка',
};

export const AdminImportsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [source, setSource] = useState(SOURCES[0].value);
  const [conflictStatus, setConflictStatus] = useState('open');
  const [mergeDrafts, setMergeDrafts] = useState<Record<string, string>>({});

  const runsQuery = useQuery({
    queryKey: ['imports', 'runs'],
    queryFn: () => adminApi.getImportRuns(1),
    refetchInterval: 5000,
  });

  const conflictsQuery = useQuery({
    queryKey: ['imports', 'conflicts', conflictStatus],
    queryFn: () => adminApi.getConflicts({ status: conflictStatus || undefined }),
  });

  const startImport = useMutation({
    mutationFn: () => adminApi.startImport(source),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['imports', 'runs'] }),
  });

  const resolve = useMutation({
    mutationFn: ({ id, action, merged }: { id: string; action: 'accept' | 'reject' | 'merge'; merged?: string }) =>
      adminApi.resolveConflict(id, action, merged),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['imports', 'conflicts'] });
      queryClient.invalidateQueries({ queryKey: ['admin'] });
    },
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Импорт данных</h1>

      <Card className={styles.sectionCard}>
        <h2>Запустить импорт</h2>
        <div className={styles.toolbar}>
          <select
            className={styles.select}
            value={source}
            aria-label="Источник импорта"
            onChange={(e) => setSource(e.target.value)}
            style={{ minWidth: 320 }}
          >
            {SOURCES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
          <Button onClick={() => startImport.mutate()} disabled={startImport.isPending}>
            {startImport.isPending ? 'Запускаем…' : 'Запустить'}
          </Button>
        </div>
        {startImport.isError && <p className={styles.error}>Не удалось запустить импорт.</p>}
        <p className={styles.statLabel}>
          Парсер работает аккуратно: пауза 1–2 секунды между запросами, до 3 повторов, таймаут 15 секунд.
          Подтверждённые вручную данные не перезаписываются — расхождения попадают в конфликты ниже.
        </p>
      </Card>

      <Card className={styles.sectionCard}>
        <h2>История импортов</h2>
        {runsQuery.isLoading && <Spinner />}
        {runsQuery.isError && <ErrorState onRetry={() => runsQuery.refetch()} />}
        {runsQuery.data && (
          <table>
            <thead>
              <tr>
                <th>Источник</th>
                <th>Статус</th>
                <th>Запущен</th>
                <th>Завершён</th>
                <th>Новых</th>
                <th>Без изменений</th>
                <th>Конфликтов</th>
                <th>Ошибок</th>
              </tr>
            </thead>
            <tbody>
              {runsQuery.data.items.map((run) => (
                <tr key={run.id}>
                  <td>{run.source}</td>
                  <td>
                    {RUN_STATUS[run.status] ?? run.status}
                    {run.error && <div className={styles.error}>{run.error}</div>}
                  </td>
                  <td>{formatDateTime(run.started_at)}</td>
                  <td>{formatDateTime(run.finished_at)}</td>
                  <td>{run.stats.new}</td>
                  <td>{run.stats.unchanged}</td>
                  <td>{run.stats.conflicts}</td>
                  <td>{run.stats.errors}</td>
                </tr>
              ))}
              {runsQuery.data.items.length === 0 && (
                <tr>
                  <td colSpan={8} className={styles.statLabel}>
                    Импорты ещё не запускались.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </Card>

      <Card className={styles.sectionCard}>
        <h2>Конфликты импорта</h2>
        <div className={styles.toolbar}>
          <select
            className={styles.select}
            value={conflictStatus}
            aria-label="Статус конфликта"
            onChange={(e) => setConflictStatus(e.target.value)}
          >
            <option value="open">Открытые</option>
            <option value="accepted">Принятые</option>
            <option value="rejected">Отклонённые</option>
            <option value="merged">Объединённые</option>
            <option value="">Все</option>
          </select>
        </div>

        {conflictsQuery.isLoading && <Spinner />}
        {conflictsQuery.isError && <ErrorState onRetry={() => conflictsQuery.refetch()} />}
        {conflictsQuery.data && conflictsQuery.data.items.length === 0 && (
          <p className={styles.statLabel}>Конфликтов нет.</p>
        )}
        {conflictsQuery.data?.items.map((c) => (
          <div key={c.id} style={{ borderTop: '1px solid var(--color-border)', paddingTop: 16, marginTop: 16 }}>
            <p style={{ margin: 0 }}>
              <strong>{c.entity_label}</strong> · поле <code>{c.field}</code>
              <span className={styles.statLabel}>
                {' '}
                · импорт {formatDateTime(c.imported_at)}
                {c.source_url && (
                  <>
                    {' '}
                    ·{' '}
                    <a href={c.source_url} target="_blank" rel="noopener noreferrer">
                      источник
                    </a>
                  </>
                )}
              </span>
            </p>
            <div className={styles.conflictValues}>
              <div className={styles.conflictBox}>
                <div className={styles.statLabel}>Текущее значение</div>
                {c.current_value ?? <em>пусто</em>}
              </div>
              <div className={`${styles.conflictBox} ${styles.conflictBoxNew}`}>
                <div className={styles.statLabel}>Новое значение из парсера</div>
                {c.new_value ?? <em>пусто</em>}
              </div>
            </div>
            {c.status === 'open' ? (
              <div className={styles.rowActions}>
                <Button size="sm" onClick={() => resolve.mutate({ id: c.id, action: 'accept' })}>
                  Принять новое
                </Button>
                <Button size="sm" variant="ghost" onClick={() => resolve.mutate({ id: c.id, action: 'reject' })}>
                  Оставить текущее
                </Button>
                <input
                  className={styles.input}
                  placeholder="Объединённое значение…"
                  value={mergeDrafts[c.id] ?? ''}
                  aria-label="Объединённое значение"
                  onChange={(e) => setMergeDrafts({ ...mergeDrafts, [c.id]: e.target.value })}
                  style={{ flex: 1, minWidth: 200 }}
                />
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={!(mergeDrafts[c.id] ?? '').trim()}
                  onClick={() => resolve.mutate({ id: c.id, action: 'merge', merged: mergeDrafts[c.id] })}
                >
                  Объединить
                </Button>
              </div>
            ) : (
              <p className={styles.statLabel}>Статус: {c.status}</p>
            )}
          </div>
        ))}
      </Card>
    </div>
  );
};

export default AdminImportsPage;
