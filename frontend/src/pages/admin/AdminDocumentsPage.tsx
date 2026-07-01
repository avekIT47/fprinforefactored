import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { DOCUMENT_CATEGORIES } from '@/entities/document/api/documentsApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { Pagination } from '@/shared/ui/Pagination/Pagination';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

export const AdminDocumentsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [uploadFor, setUploadFor] = useState<string | null>(null);
  const [form, setForm] = useState({
    title: '',
    category: 'polozhenie',
    description: '',
    external_url: '',
  });

  const listQuery = useQuery({
    queryKey: ['admin', 'documents', page],
    queryFn: () => adminApi.getDocuments({ page }),
  });

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['admin', 'documents'] });

  const create = useMutation({
    mutationFn: () =>
      adminApi.createDocument({
        title: form.title,
        category: form.category,
        description: form.description || null,
        external_url: form.external_url || null,
      }),
    onSuccess: () => {
      setForm({ ...form, title: '', description: '', external_url: '' });
      setError('');
      invalidate();
    },
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось создать.'),
  });

  const upload = useMutation({
    mutationFn: ({ id, file }: { id: string; file: File }) => adminApi.uploadDocumentFile(id, file),
    onSuccess: () => {
      setUploadFor(null);
      invalidate();
    },
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось загрузить файл.'),
  });

  const remove = useMutation({
    mutationFn: (id: string) => adminApi.deleteDocument(id),
    onSuccess: invalidate,
    onError: (err: unknown) => setError(err instanceof ApiError ? err.detail : 'Не удалось удалить.'),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Документы</h1>

      <Card className={styles.sectionCard}>
        <h2>Добавить документ</h2>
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
            <span className={styles.fieldLabel}>Категория</span>
            <select
              className={styles.select}
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            >
              {Object.entries(DOCUMENT_CATEGORIES).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Описание</span>
            <input
              className={styles.input}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Внешняя ссылка</span>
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
        {listQuery.isLoading && <Spinner />}
        {listQuery.isError && <ErrorState onRetry={() => listQuery.refetch()} />}
        {listQuery.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Название</th>
                  <th>Категория</th>
                  <th>Файл</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {listQuery.data.items.map((d) => (
                  <tr key={d.id}>
                    <td>{d.title}</td>
                    <td>{DOCUMENT_CATEGORIES[d.category] ?? d.category}</td>
                    <td>
                      {d.file_url ? (
                        <a href={d.file_url} target="_blank" rel="noopener noreferrer">
                          файл
                        </a>
                      ) : d.external_url ? (
                        <a href={d.external_url} target="_blank" rel="noopener noreferrer">
                          ссылка
                        </a>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <div className={styles.rowActions}>
                        {uploadFor === d.id ? (
                          <input
                            type="file"
                            accept=".pdf,.xls,.xlsx,.doc,.docx"
                            onChange={(e) => {
                              const file = e.target.files?.[0];
                              if (file) upload.mutate({ id: d.id, file });
                            }}
                          />
                        ) : (
                          <Button size="sm" variant="ghost" onClick={() => setUploadFor(d.id)}>
                            Загрузить файл
                          </Button>
                        )}
                        <Button size="sm" variant="danger" onClick={() => remove.mutate(d.id)}>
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

export default AdminDocumentsPage;
