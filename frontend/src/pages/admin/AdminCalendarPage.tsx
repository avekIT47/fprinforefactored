import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { formatDateRange } from '@/shared/lib/format';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

export const AdminCalendarPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    title: '',
    starts_on: '',
    ends_on: '',
    city: '',
    region_code: '',
    discipline: '',
    level: '',
  });

  const mapQuery = useQuery({ queryKey: ['regions', 'map'], queryFn: regionsApi.getMap, staleTime: 300_000 });
  const listQuery = useQuery({
    queryKey: ['admin', 'calendar', page],
    queryFn: () => adminApi.getCompetitions({ page }),
  });

  const create = useMutation({
    mutationFn: () =>
      adminApi.createCompetition({
        title: form.title,
        starts_on: form.starts_on,
        ends_on: form.ends_on || null,
        city: form.city || null,
        region_code: form.region_code || null,
        discipline: form.discipline || null,
        level: form.level || null,
      }),
    onSuccess: () => {
      setForm({ ...form, title: '', starts_on: '', ends_on: '' });
      setError('');
      queryClient.invalidateQueries({ queryKey: ['admin', 'calendar'] });
    },
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось создать.'),
  });

  const remove = useMutation({
    mutationFn: (id: string) => adminApi.deleteCompetition(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'calendar'] }),
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось удалить.'),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Календарь соревнований</h1>

      <Card className={styles.sectionCard}>
        <h2>Добавить соревнование</h2>
        <div className={styles.formGrid}>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Название</span>
            <input
              className={styles.input}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Начало</span>
            <input
              className={styles.input}
              type="date"
              value={form.starts_on}
              onChange={(e) => setForm({ ...form, starts_on: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Окончание</span>
            <input
              className={styles.input}
              type="date"
              value={form.ends_on}
              onChange={(e) => setForm({ ...form, ends_on: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Город</span>
            <input
              className={styles.input}
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Регион</span>
            <select
              className={styles.select}
              value={form.region_code}
              onChange={(e) => setForm({ ...form, region_code: e.target.value })}
            >
              <option value="">—</option>
              {(mapQuery.data ?? []).map((r) => (
                <option key={r.code} value={r.code}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Уровень</span>
            <select
              className={styles.select}
              value={form.level}
              onChange={(e) => setForm({ ...form, level: e.target.value })}
            >
              <option value="">—</option>
              <option value="Всероссийский">Всероссийский</option>
              <option value="Федеральный округ">Федеральный округ</option>
              <option value="Региональный">Региональный</option>
            </select>
          </label>
        </div>
        {error && <p className={styles.error}>{error}</p>}
        <div style={{ marginTop: 16 }}>
          <Button
            onClick={() => create.mutate()}
            disabled={create.isPending || !form.title.trim() || !form.starts_on}
          >
            Добавить
          </Button>
        </div>
      </Card>

      <Card>
        {listQuery.isLoading && <Spinner />}
        {listQuery.isError && <ErrorState onRetry={() => listQuery.refetch()} />}
        {listQuery.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Даты</th>
                  <th>Название</th>
                  <th>Место</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {listQuery.data.items.map((c) => (
                  <tr key={c.id}>
                    <td>{formatDateRange(c.starts_on, c.ends_on)}</td>
                    <td>{c.title}</td>
                    <td>
                      {[c.city, c.region_name].filter(Boolean).join(', ') || '—'}
                    </td>
                    <td>
                      <Button size="sm" variant="danger" onClick={() => remove.mutate(c.id)}>
                        Удалить
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={listQuery.data.page} pages={listQuery.data.pages} onChange={setPage} />
          </>
        )}
      </Card>
    </div>
  );
};

export default AdminCalendarPage;
