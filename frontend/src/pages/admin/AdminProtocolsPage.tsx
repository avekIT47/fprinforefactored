import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

export const AdminProtocolsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [q, setQ] = useState('');
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    title: '',
    year: new Date().getFullYear(),
    discipline: '',
    competition_type: '',
    region_code: '',
    external_url: '',
  });
  const [uploadFor, setUploadFor] = useState<string | null>(null);

  const mapQuery = useQuery({ queryKey: ['regions', 'map'], queryFn: regionsApi.getMap, staleTime: 300_000 });
  const listQuery = useQuery({
    queryKey: ['admin', 'protocols', q, page],
    queryFn: () => adminApi.getProtocols({ q: q || undefined, page }),
  });

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['admin', 'protocols'] });

  const create = useMutation({
    mutationFn: () =>
      adminApi.createProtocol({
        title: form.title,
        year: form.year,
        discipline: form.discipline || null,
        competition_type: form.competition_type || null,
        region_code: form.region_code || null,
        external_url: form.external_url || null,
      }),
    onSuccess: () => {
      setForm({ ...form, title: '', external_url: '' });
      setError('');
      invalidate();
    },
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось создать.'),
  });

  const upload = useMutation({
    mutationFn: ({ id, file }: { id: string; file: File }) => adminApi.uploadProtocolFile(id, file),
    onSuccess: () => {
      setUploadFor(null);
      invalidate();
    },
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось загрузить файл.'),
  });

  const reindex = useMutation({
    mutationFn: (id: string) => adminApi.reindexProtocol(id),
    onSuccess: invalidate,
  });

  const remove = useMutation({
    mutationFn: (id: string) => adminApi.deleteProtocol(id),
    onSuccess: invalidate,
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось удалить.'),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Протоколы</h1>

      <Card className={styles.sectionCard}>
        <h2>Добавить протокол</h2>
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
            <span className={styles.fieldLabel}>Год</span>
            <input
              className={styles.input}
              type="number"
              min={1990}
              max={2100}
              value={form.year}
              onChange={(e) => setForm({ ...form, year: Number(e.target.value) })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Дисциплина</span>
            <select
              className={styles.select}
              value={form.discipline}
              onChange={(e) => setForm({ ...form, discipline: e.target.value })}
            >
              <option value="">—</option>
              <option value="Троеборье">Троеборье</option>
              <option value="Троеборье классическое">Троеборье классическое</option>
              <option value="Жим">Жим</option>
              <option value="Жим классический">Жим классический</option>
              <option value="Становая тяга">Становая тяга</option>
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Тип соревнования</span>
            <select
              className={styles.select}
              value={form.competition_type}
              onChange={(e) => setForm({ ...form, competition_type: e.target.value })}
            >
              <option value="">—</option>
              <option value="Чемпионат России">Чемпионат России</option>
              <option value="Первенство России">Первенство России</option>
              <option value="Кубок России">Кубок России</option>
              <option value="Региональное">Региональное</option>
              <option value="Другое">Другое</option>
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Регион</span>
            <select
              className={styles.select}
              value={form.region_code}
              onChange={(e) => setForm({ ...form, region_code: e.target.value })}
            >
              <option value="">Россия (без региона)</option>
              {(mapQuery.data ?? []).map((r) => (
                <option key={r.code} value={r.code}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Внешняя ссылка (если файл не загружается)</span>
            <input
              className={styles.input}
              placeholder="https://…"
              value={form.external_url}
              onChange={(e) => setForm({ ...form, external_url: e.target.value })}
            />
          </label>
        </div>
        {error && <p className={styles.error}>{error}</p>}
        <div style={{ marginTop: 16 }}>
          <Button onClick={() => create.mutate()} disabled={create.isPending || !form.title.trim()}>
            Создать
          </Button>
        </div>
      </Card>

      <Card>
        <div className={styles.toolbar}>
          <input
            type="search"
            className={styles.input}
            placeholder="Поиск протокола…"
            value={q}
            aria-label="Поиск протокола"
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
            style={{ flex: 1 }}
          />
        </div>
        {listQuery.isLoading && <Spinner />}
        {listQuery.isError && <ErrorState onRetry={() => listQuery.refetch()} />}
        {listQuery.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Название</th>
                  <th>Год</th>
                  <th>Регион</th>
                  <th>Файл</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>
                {listQuery.data.items.map((p) => (
                  <tr key={p.id}>
                    <td>{p.title}</td>
                    <td>{p.year}</td>
                    <td>{p.region_name ?? 'Россия'}</td>
                    <td>
                      {p.file_url ? (
                        <a href={p.file_url} target="_blank" rel="noopener noreferrer">
                          файл
                        </a>
                      ) : p.external_url ? (
                        <a href={p.external_url} target="_blank" rel="noopener noreferrer">
                          внешняя ссылка
                        </a>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <div className={styles.rowActions}>
                        {uploadFor === p.id ? (
                          <input
                            type="file"
                            accept=".pdf,.xls,.xlsx,.doc,.docx"
                            onChange={(e) => {
                              const file = e.target.files?.[0];
                              if (file) upload.mutate({ id: p.id, file });
                            }}
                          />
                        ) : (
                          <Button size="sm" variant="ghost" onClick={() => setUploadFor(p.id)}>
                            Загрузить файл
                          </Button>
                        )}
                        <Button size="sm" variant="ghost" onClick={() => reindex.mutate(p.id)}>
                          Переиндексировать
                        </Button>
                        <Button size="sm" variant="danger" onClick={() => remove.mutate(p.id)}>
                          Удалить
                        </Button>
                      </div>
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

export default AdminProtocolsPage;
