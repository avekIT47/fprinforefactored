import React, { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/features/auth/useAuth';
import { Button } from '@/shared/ui/Button/Button';
import { Card } from '@/shared/ui/Card/Card';
import { usePageMeta } from '@/shared/lib/seo';
import { ApiError } from '@/shared/api/client';
import styles from './admin.module.css';

export const LoginPage: React.FC = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  usePageMeta({ title: 'Вход в админку | ФПР', noindex: true });

  if (user) {
    const from = (location.state as { from?: string } | null)?.from ?? '/admin/dashboard';
    return <Navigate to={from} replace />;
  }

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    try {
      await login.mutateAsync({ email, password });
      const from = (location.state as { from?: string } | null)?.from ?? '/admin/dashboard';
      navigate(from, { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError('Неверный email или пароль.');
      } else if (err instanceof ApiError && err.status === 429) {
        setError('Слишком много попыток. Подождите минуту.');
      } else {
        setError('Не удалось войти. Попробуйте позже.');
      }
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'var(--color-navy)',
        padding: 16,
      }}
    >
      <Card style={{ width: 380, maxWidth: '100%' }}>
        <h1 style={{ fontSize: 'var(--text-xl)', marginBottom: 16 }}>Вход в админку ФПР</h1>
        <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Email</span>
            <input
              type="email"
              className={styles.input}
              value={email}
              required
              autoComplete="username"
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label className={styles.field}>
            <span className={styles.fieldLabel}>Пароль</span>
            <input
              type="password"
              className={styles.input}
              value={password}
              required
              autoComplete="current-password"
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {error && <p className={styles.error}>{error}</p>}
          <Button type="submit" disabled={login.isPending}>
            {login.isPending ? 'Входим…' : 'Войти'}
          </Button>
        </form>
      </Card>
    </div>
  );
};

export default LoginPage;
