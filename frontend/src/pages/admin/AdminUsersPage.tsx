import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@/entities/admin/api/adminApi';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import type { User, UserRole } from '@/shared/api/types';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

const ROLES: { value: UserRole; label: string }[] = [
  { value: 'administrator', label: 'Администратор' },
  { value: 'region_editor', label: 'Редактор регионов' },
  { value: 'moderator', label: 'Модератор' },
];

const UserRow: React.FC<{ user: User }> = ({ user }) => {
  const queryClient = useQueryClient();
  const [roles, setRoles] = useState<UserRole[]>(user.roles);
  const [regionCodes, setRegionCodes] = useState<string[]>(user.region_codes);
  const [error, setError] = useState('');

  const mapQuery = useQuery({ queryKey: ['regions', 'map'], queryFn: regionsApi.getMap, staleTime: 300_000 });

  const update = useMutation({
    mutationFn: (payload: Parameters<typeof adminApi.updateUser>[1]) =>
      adminApi.updateUser(user.id, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin', 'users'] }),
    onError: (err: unknown) =>
      setError(err instanceof ApiError ? err.detail : 'Не удалось сохранить.'),
  });

  const toggleRole = (role: UserRole) => {
    setRoles((prev) => (prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]));
  };

  return (
    <div style={{ borderTop: '1px solid var(--color-border)', paddingTop: 16, marginTop: 16 }}>
      <p style={{ margin: '0 0 8px' }}>
        <strong>{user.full_name}</strong> · {user.email} ·{' '}
        {user.is_active ? 'активен' : <span className={styles.error}>заблокирован</span>}
      </p>
      <div className={styles.toolbar}>
        {ROLES.map((r) => (
          <label key={r.value} style={{ fontSize: 14 }}>
            <input type="checkbox" checked={roles.includes(r.value)} onChange={() => toggleRole(r.value)} />{' '}
            {r.label}
          </label>
        ))}
      </div>
      {roles.includes('region_editor') && (
        <label className={styles.field} style={{ marginBottom: 12 }}>
          <span className={styles.fieldLabel}>Назначенные регионы (Ctrl+клик — несколько)</span>
          <select
            multiple
            className={styles.select}
            value={regionCodes}
            size={6}
            onChange={(e) =>
              setRegionCodes(Array.from(e.target.selectedOptions).map((o) => o.value))
            }
          >
            {(mapQuery.data ?? []).map((r) => (
              <option key={r.code} value={r.code}>
                {r.name} ({r.code})
              </option>
            ))}
          </select>
        </label>
      )}
      {error && <p className={styles.error}>{error}</p>}
      <div className={styles.rowActions}>
        <Button
          size="sm"
          onClick={() => update.mutate({ roles, region_codes: regionCodes })}
          disabled={update.isPending}
        >
          Сохранить
        </Button>
        <Button
          size="sm"
          variant={user.is_active ? 'danger' : 'secondary'}
          onClick={() => update.mutate({ is_active: !user.is_active })}
        >
          {user.is_active ? 'Заблокировать' : 'Разблокировать'}
        </Button>
      </div>
    </div>
  );
};

export const AdminUsersPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ email: '', full_name: '', password: '', role: 'region_editor' });
  const [error, setError] = useState('');

  const usersQuery = useQuery({ queryKey: ['admin', 'users'], queryFn: () => adminApi.getUsers(1) });

  const createUser = useMutation({
    mutationFn: () =>
      adminApi.createUser({
        email: form.email,
        full_name: form.full_name,
        password: form.password,
        roles: [form.role],
      }),
    onSuccess: () => {
      setForm({ email: '', full_name: '', password: '', role: 'region_editor' });
      setError('');
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });
    },
    onError: (err: unknown) =>
      setError(err instanceof ApiError ? err.detail : 'Не удалось создать пользователя.'),
  });

  return (
    <div>
      <h1 className={styles.pageTitle}>Пользователи и роли</h1>

      <Card className={styles.sectionCard}>
        <h2>Новый пользователь</h2>
        <div className={styles.toolbar}>
          <input
            className={styles.input}
            type="email"
            placeholder="email@example.com"
            value={form.email}
            aria-label="Email"
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
          <input
            className={styles.input}
            placeholder="ФИО"
            value={form.full_name}
            aria-label="ФИО"
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
          <input
            className={styles.input}
            type="password"
            placeholder="Пароль (мин. 10 символов)"
            value={form.password}
            aria-label="Пароль"
            onChange={(e) => setForm({ ...form, password: e.target.value })}
          />
          <select
            className={styles.select}
            value={form.role}
            aria-label="Роль"
            onChange={(e) => setForm({ ...form, role: e.target.value })}
          >
            {ROLES.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>
          <Button
            onClick={() => createUser.mutate()}
            disabled={createUser.isPending || !form.email || form.password.length < 10 || !form.full_name}
          >
            Создать
          </Button>
        </div>
        {error && <p className={styles.error}>{error}</p>}
      </Card>

      <Card>
        <h2>Все пользователи</h2>
        {usersQuery.isLoading && <Spinner />}
        {usersQuery.isError && <ErrorState onRetry={() => usersQuery.refetch()} />}
        {usersQuery.data?.items.map((u) => <UserRow key={u.id} user={u} />)}
      </Card>
    </div>
  );
};

export default AdminUsersPage;
