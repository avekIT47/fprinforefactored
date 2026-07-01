import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { ApiError } from '@/shared/api/client';
import type { DataStatus } from '@/shared/api/types';
import styles from './admin.module.css';

const FALLBACK_LOGO = '/fpr-logo.webp';

export const AdminRegionEditPage: React.FC = () => {
  const { id = '' } = useParams();
  const queryClient = useQueryClient();
  const [message, setMessage] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['admin', 'region', id],
    queryFn: () => adminApi.getRegion(id),
    enabled: Boolean(id),
  });

  const branch = data?.branch ?? null;

  const [form, setForm] = useState({
    official_name: '',
    short_name: '',
    description: '',
    status: 'unknown',
    data_status: 'missing' as DataStatus,
  });

  useEffect(() => {
    if (branch) {
      setForm({
        official_name: branch.official_name ?? '',
        short_name: branch.short_name ?? '',
        description: branch.description ?? '',
        status: branch.status ?? 'unknown',
        data_status: branch.data_status ?? 'missing',
      });
    }
  }, [branch]);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['admin', 'region', id] });
    queryClient.invalidateQueries({ queryKey: ['admin', 'regions'] });
  };

  const onError = (err: unknown) => {
    if (err instanceof ApiError && err.status === 403) {
      setMessage({ kind: 'err', text: 'Недостаточно прав для изменения этого региона.' });
    } else {
      setMessage({ kind: 'err', text: 'Не удалось сохранить изменения.' });
    }
  };

  const saveBranch = useMutation({
    mutationFn: () => {
      if (!branch) throw new Error('no branch');
      return adminApi.updateBranch(branch.id, {
        official_name: form.official_name,
        short_name: form.short_name || null,
        description: form.description || null,
        status: form.status,
        data_status: form.data_status,
      });
    },
    onSuccess: () => {
      setMessage({ kind: 'ok', text: 'Изменения сохранены (или отправлены на модерацию).' });
      invalidate();
    },
    onError,
  });

  const uploadLogo = useMutation({
    mutationFn: (file: File) => {
      if (!branch) throw new Error('no branch');
      return adminApi.uploadLogo(branch.id, file);
    },
    onSuccess: () => {
      setMessage({ kind: 'ok', text: 'Логотип загружен.' });
      invalidate();
    },
    onError: (err: unknown) => {
      if (err instanceof ApiError) setMessage({ kind: 'err', text: err.detail });
      else setMessage({ kind: 'err', text: 'Не удалось загрузить логотип.' });
    },
  });

  // Контакты
  const [newContact, setNewContact] = useState({ kind: 'email', value: '', label: '' });
  const addContact = useMutation({
    mutationFn: () => {
      if (!branch) throw new Error('no branch');
      return adminApi.addContact(branch.id, {
        kind: newContact.kind as 'email' | 'phone' | 'address' | 'other',
        value: newContact.value,
        label: newContact.label || null,
        is_primary: false,
      });
    },
    onSuccess: () => {
      setNewContact({ kind: 'email', value: '', label: '' });
      invalidate();
    },
    onError,
  });
  const removeContact = useMutation({
    mutationFn: (contactId: string) => adminApi.deleteContact(contactId),
    onSuccess: invalidate,
    onError,
  });

  // Ссылки
  const [newLink, setNewLink] = useState({ kind: 'website', url: '', title: '', is_primary: false });
  const addLink = useMutation({
    mutationFn: () => {
      if (!branch) throw new Error('no branch');
      return adminApi.addLink(branch.id, {
        kind: newLink.kind as 'website' | 'vk' | 'telegram' | 'instagram' | 'youtube' | 'other',
        url: newLink.url,
        title: newLink.title || null,
        is_primary: newLink.is_primary,
      });
    },
    onSuccess: () => {
      setNewLink({ kind: 'website', url: '', title: '', is_primary: false });
      invalidate();
    },
    onError,
  });
  const removeLink = useMutation({
    mutationFn: (linkId: string) => adminApi.deleteLink(linkId),
    onSuccess: invalidate,
    onError,
  });
  const toggleStale = useMutation({
    mutationFn: ({ linkId, isStale }: { linkId: string; isStale: boolean }) =>
      adminApi.updateLink(linkId, { is_stale: isStale }),
    onSuccess: invalidate,
    onError,
  });

  // Руководители
  const [newPerson, setNewPerson] = useState({ full_name: '', role: 'Руководитель', email: '', phone: '' });
  const addPerson = useMutation({
    mutationFn: () => {
      if (!branch) throw new Error('no branch');
      return adminApi.addPerson(branch.id, {
        full_name: newPerson.full_name,
        role: newPerson.role,
        email: newPerson.email || null,
        phone: newPerson.phone || null,
      });
    },
    onSuccess: () => {
      setNewPerson({ full_name: '', role: 'Руководитель', email: '', phone: '' });
      invalidate();
    },
    onError,
  });
  const removePerson = useMutation({
    mutationFn: (personId: string) => adminApi.deletePerson(personId),
    onSuccess: invalidate,
    onError,
  });

  if (isLoading) return <Spinner />;
  if (isError || !data) {
    const forbidden = error instanceof ApiError && error.status === 403;
    return (
      <ErrorState
        title={forbidden ? 'Нет доступа к этому региону' : 'Не удалось загрузить регион'}
        message={forbidden ? 'Регион не входит в список назначенных вам регионов.' : undefined}
        onRetry={forbidden ? undefined : () => refetch()}
      />
    );
  }

  return (
    <div>
      <p>
        <Link to="/admin/regions">← Все регионы</Link>
      </p>
      <h1 className={styles.pageTitle}>
        {data.name} <span style={{ color: 'var(--color-text-muted)', fontSize: 18 }}>({data.code})</span>
      </h1>

      {message && (
        <p className={message.kind === 'ok' ? styles.success : styles.error}>{message.text}</p>
      )}

      <Card className={styles.sectionCard}>
        <h2>Отделение федерации</h2>
        <div className={styles.formGrid}>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Официальное название</span>
            <input
              className={styles.input}
              value={form.official_name}
              onChange={(e) => setForm({ ...form, official_name: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Короткое название</span>
            <input
              className={styles.input}
              value={form.short_name}
              onChange={(e) => setForm({ ...form, short_name: e.target.value })}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Статус отделения</span>
            <select
              className={styles.select}
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="active">Действует</option>
              <option value="inactive">Не действует</option>
              <option value="unknown">Неизвестно</option>
            </select>
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Статус данных</span>
            <select
              className={styles.select}
              value={form.data_status}
              onChange={(e) => setForm({ ...form, data_status: e.target.value as DataStatus })}
            >
              <option value="confirmed">Подтверждено</option>
              <option value="needs_review">Требует проверки</option>
              <option value="missing">Нет данных</option>
            </select>
          </label>
        </div>
        <label className={styles.field} style={{ marginTop: 16 }}>
          <span className={styles.fieldLabel}>Описание</span>
          <textarea
            className={styles.textarea}
            rows={4}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
        </label>
        <div style={{ marginTop: 16 }}>
          <Button onClick={() => saveBranch.mutate()} disabled={saveBranch.isPending}>
            {saveBranch.isPending ? 'Сохраняем…' : 'Сохранить'}
          </Button>
        </div>
      </Card>

      <Card className={styles.sectionCard}>
        <h2>Логотип</h2>
        <div style={{ display: 'flex', gap: 24, alignItems: 'center', flexWrap: 'wrap' }}>
          <img
            src={branch?.logo_url ?? FALLBACK_LOGO}
            alt="Текущий логотип"
            width={96}
            height={96}
            style={{ objectFit: 'contain', border: '1px solid var(--color-border)', borderRadius: 8 }}
            onError={(e) => {
              (e.currentTarget as HTMLImageElement).src = FALLBACK_LOGO;
            }}
          />
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Загрузить новый (PNG/JPG/WebP/SVG, до 5 МБ)</span>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp,image/svg+xml"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) uploadLogo.mutate(file);
              }}
            />
          </label>
        </div>
      </Card>

      <Card className={styles.sectionCard}>
        <h2>Сайты и соцсети</h2>
        <table>
          <tbody>
            {(branch?.links ?? []).map((l) => (
              <tr key={l.id}>
                <td>{l.kind}</td>
                <td style={{ wordBreak: 'break-all' }}>
                  <a href={l.url} target="_blank" rel="noopener noreferrer">
                    {l.url}
                  </a>
                  {l.is_primary && ' · основной'}
                </td>
                <td>
                  <div className={styles.rowActions}>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => toggleStale.mutate({ linkId: l.id, isStale: !l.is_stale })}
                    >
                      {l.is_stale ? 'Снять метку «неактуален»' : 'Пометить неактуальным'}
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => removeLink.mutate(l.id)}>
                      Удалить
                    </Button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className={styles.toolbar} style={{ marginTop: 12 }}>
          <select
            className={styles.select}
            value={newLink.kind}
            aria-label="Тип ссылки"
            onChange={(e) => setNewLink({ ...newLink, kind: e.target.value })}
          >
            <option value="website">Сайт</option>
            <option value="vk">ВКонтакте</option>
            <option value="telegram">Telegram</option>
            <option value="youtube">YouTube</option>
            <option value="other">Другое</option>
          </select>
          <input
            className={styles.input}
            placeholder="https://…"
            value={newLink.url}
            aria-label="URL"
            onChange={(e) => setNewLink({ ...newLink, url: e.target.value })}
            style={{ flex: 1, minWidth: 220 }}
          />
          <label style={{ fontSize: 14 }}>
            <input
              type="checkbox"
              checked={newLink.is_primary}
              onChange={(e) => setNewLink({ ...newLink, is_primary: e.target.checked })}
            />{' '}
            основной
          </label>
          <Button size="sm" onClick={() => addLink.mutate()} disabled={!newLink.url.startsWith('http')}>
            Добавить
          </Button>
        </div>
      </Card>

      <Card className={styles.sectionCard}>
        <h2>Контакты</h2>
        <table>
          <tbody>
            {(branch?.contacts ?? []).map((c) => (
              <tr key={c.id}>
                <td>{c.kind}</td>
                <td>{c.value}</td>
                <td>{c.label ?? ''}</td>
                <td>
                  <Button size="sm" variant="danger" onClick={() => removeContact.mutate(c.id)}>
                    Удалить
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className={styles.toolbar} style={{ marginTop: 12 }}>
          <select
            className={styles.select}
            value={newContact.kind}
            aria-label="Тип контакта"
            onChange={(e) => setNewContact({ ...newContact, kind: e.target.value })}
          >
            <option value="email">Email</option>
            <option value="phone">Телефон</option>
            <option value="address">Адрес</option>
            <option value="other">Другое</option>
          </select>
          <input
            className={styles.input}
            placeholder="Значение"
            value={newContact.value}
            aria-label="Значение контакта"
            onChange={(e) => setNewContact({ ...newContact, value: e.target.value })}
            style={{ flex: 1, minWidth: 200 }}
          />
          <input
            className={styles.input}
            placeholder="Подпись (необязательно)"
            value={newContact.label}
            aria-label="Подпись"
            onChange={(e) => setNewContact({ ...newContact, label: e.target.value })}
          />
          <Button size="sm" onClick={() => addContact.mutate()} disabled={!newContact.value.trim()}>
            Добавить
          </Button>
        </div>
      </Card>

      <Card className={styles.sectionCard}>
        <h2>Руководители</h2>
        <table>
          <tbody>
            {(branch?.people ?? []).map((p) => (
              <tr key={p.id}>
                <td>{p.full_name}</td>
                <td>{p.role}</td>
                <td>{p.email ?? ''}</td>
                <td>{p.phone ?? ''}</td>
                <td>
                  <Button size="sm" variant="danger" onClick={() => removePerson.mutate(p.id)}>
                    Удалить
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className={styles.toolbar} style={{ marginTop: 12 }}>
          <input
            className={styles.input}
            placeholder="ФИО"
            value={newPerson.full_name}
            aria-label="ФИО"
            onChange={(e) => setNewPerson({ ...newPerson, full_name: e.target.value })}
            style={{ flex: 1, minWidth: 180 }}
          />
          <input
            className={styles.input}
            placeholder="Должность"
            value={newPerson.role}
            aria-label="Должность"
            onChange={(e) => setNewPerson({ ...newPerson, role: e.target.value })}
          />
          <input
            className={styles.input}
            placeholder="Email"
            value={newPerson.email}
            aria-label="Email руководителя"
            onChange={(e) => setNewPerson({ ...newPerson, email: e.target.value })}
          />
          <input
            className={styles.input}
            placeholder="Телефон"
            value={newPerson.phone}
            aria-label="Телефон руководителя"
            onChange={(e) => setNewPerson({ ...newPerson, phone: e.target.value })}
          />
          <Button size="sm" onClick={() => addPerson.mutate()} disabled={!newPerson.full_name.trim()}>
            Добавить
          </Button>
        </div>
      </Card>
    </div>
  );
};

export default AdminRegionEditPage;
