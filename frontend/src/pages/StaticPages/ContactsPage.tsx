import React, { useState } from 'react';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Button } from '@/shared/ui/Button/Button';
import { usePageMeta } from '@/shared/lib/seo';
import { api } from '@/shared/api/client';
import shared from '@/styles/shared.module.css';

export const ContactsPage: React.FC = () => {
  const [message, setMessage] = useState('');
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  usePageMeta({
    title: 'Контакты — ФПР',
    description: 'Контакты Федерации пауэрлифтинга России и форма обратной связи.',
    canonicalPath: '/contacts',
  });

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSending(true);
    setError('');
    try {
      await api.post('/feedback', { message, email: email || null });
      setSent(true);
    } catch {
      setError('Не удалось отправить сообщение. Попробуйте позже.');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Контакты' }]} />
      <h1>Контакты</h1>
      <div style={{ display: 'grid', gap: 24, gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))' }}>
        <Card>
          <h2>Федерация пауэрлифтинга России</h2>
          <p className={shared.muted}>
            Контакты региональных отделений опубликованы на страницах регионов. Выберите регион
            на карте или в списке.
          </p>
        </Card>
        <Card>
          <h2>Обратная связь</h2>
          {sent ? (
            <p style={{ color: 'var(--color-success)' }}>
              Спасибо! Сообщение принято и будет рассмотрено модераторами.
            </p>
          ) : (
            <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <input
                type="email"
                className={shared.input}
                placeholder="Ваш email (необязательно)"
                value={email}
                aria-label="Email"
                onChange={(e) => setEmail(e.target.value)}
              />
              <textarea
                className={shared.input}
                placeholder="Сообщение…"
                rows={5}
                required
                minLength={5}
                value={message}
                aria-label="Сообщение"
                onChange={(e) => setMessage(e.target.value)}
                style={{ resize: 'vertical' }}
              />
              {error && <p style={{ color: 'var(--color-danger)', margin: 0 }}>{error}</p>}
              <Button type="submit" disabled={sending || message.trim().length < 5}>
                {sending ? 'Отправляем…' : 'Отправить'}
              </Button>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
};

export default ContactsPage;
