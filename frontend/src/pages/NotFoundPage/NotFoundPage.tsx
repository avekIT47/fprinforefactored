import React from 'react';
import { Link } from 'react-router-dom';
import { usePageMeta } from '@/shared/lib/seo';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';

export const NotFoundPage: React.FC = () => {
  usePageMeta({ title: 'Страница не найдена | ФПР', noindex: true });
  return (
    <div className="container">
      <EmptyState
        title="404 — страница не найдена"
        hint="Возможно, адрес изменился или страница была удалена."
      >
        <Link to="/">Вернуться на главную</Link>
      </EmptyState>
    </div>
  );
};

export default NotFoundPage;
