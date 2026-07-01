import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

const EMPTY = { title: '', excerpt: '', body: '', is_published: true };

export const AdminNewsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [form, setForm] = useState(EMPTY);

  const listQuery = useQuery({
    queryKey: ['admin', 'news', page],
    queryFn: () => adminApi.getNews({ page }),
  });

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['admin', 'news'] });
  const onError = (fallback: string) => (err: unknown) =>
    setError(err instanceof ApiError ? err.detail : fallback);

  const create = useMutation({
    mutationFn: () =>
      adminApi.createNews({
        title: form.title,
        excerpt: form.excerpt || null,
        body: form.body || null,
        is_published: form.is_published,
      }),
    onSuccess: () => {
      setForm(EMPTY);
      setError('');
      invalidate();
    },
    onError: onError('Не удалось создать новость.'),
  });

  const togglePublish = useMutation({
    mutationFn: ({ id, is_published }: { id: string; is_published: boolean }) =>
      adminApi.updateNews(id, { is_published }),
    onSuccess: invalidate,
    onError: onError('Не удалось изменить публикацию.'),
  });

  const remove = useMutation({
    mutationFn: (id: string) => adminApi.deleteNews(id),
    onSuccess: invalidate,
    onError: onError('Не удалось удалить.'),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Новости</h1>

      <Card className={styles.sectionCard}>
        <h2>Добавить новость</h2>
        <div className={styles.formGrid}>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Заголовок</span>
            <input
              className={styles.input}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Краткое описание</span>
            <input
              className={styles.input}
              value={form.excerpt}
              onChange={(e) => setForm({ ...form, excerpt: e.target.value })}
            />
          </label>
          <label className={styles.field} style={{ gridColumn: '1 / -1' }}>
            <span className={styles.fieldLabel}>Текст</span>
            <textarea
              className={styles.input}
              rows={6}
              value={form.body}
              onChange={(e) => setForm({ ...form, body: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Публиковать сразу</span>
            <input
              type="checkbox"
              checked={form.is_published}
              onChange={(e) => setForm({ ...form, is_published: e.target.checked })}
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
        {listQuery.isLoading && <Spinner />}
        {listQuery.isError && <ErrorState onRetry={() => listQuery.refetch()} />}
        {listQuery.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Заголовок</th>
                  <th>Статус</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {listQuery.data.items.map((n) => (
                  <tr key={n.id}>
                    <td>
                      <a href={`/news/${n.slug}`} target="_blank" rel="noopener noreferrer">
                        {n.title}
                      </a>
                    </td>
                    <td>{n.is_published ? 'Опубликована' : 'Черновик'}</td>
                    <td>
                      <div className={styles.rowActions}>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() =>
                            togglePublish.mutate({ id: n.id, is_published: !n.is_published })
                          }
                        >
                          {n.is_published ? 'Снять с публикации' : 'Опубликовать'}
                        </Button>
                        <Button size="sm" variant="danger" onClick={() => remove.mutate(n.id)}>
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

export default AdminNewsPage;
