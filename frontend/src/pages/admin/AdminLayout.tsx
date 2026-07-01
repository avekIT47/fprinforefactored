import React, { Suspense } from 'react';
import { Link, NavLink, Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '@/features/auth/useAuth';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { usePageMeta } from '@/shared/lib/seo';
import styles from './admin.module.css';

interface NavItem {
  to: string;
  label: string;
  adminOnly?: boolean;
  moderatorAccess?: boolean;
}

const NAV: NavItem[] = [
  { to: '/admin/dashboard', label: 'Дашборд' },
  { to: '/admin/regions', label: 'Регионы' },
  { to: '/admin/federations', label: 'Федерации' },
  { to: '/admin/protocols', label: 'Протоколы' },
  { to: '/admin/calendar', label: 'Календарь' },
  { to: '/admin/documents', label: 'Документы' },
  { to: '/admin/news', label: 'Новости', moderatorAccess: true },
  { to: '/admin/moderation', label: 'Модерация', moderatorAccess: true },
  { to: '/admin/imports', label: 'Импорт данных', adminOnly: true },
  { to: '/admin/users', label: 'Пользователи', adminOnly: true },
  { to: '/admin/audit-log', label: 'Журнал действий', adminOnly: true },
];

export const AdminLayout: React.FC = () => {
  const { user, isLoading, isAdmin, isModerator, logout } = useAuth();
  const location = useLocation();

  usePageMeta({ title: 'Админка | ФПР', noindex: true });

  if (isLoading) return <Spinner label="Проверяем доступ…" />;
  if (!user) {
    return <Navigate to="/admin/login" state={{ from: location.pathname }} replace />;
  }

  const visibleNav = NAV.filter((item) => {
    if (item.adminOnly && !isAdmin) return false;
    if (item.moderatorAccess && !(isAdmin || isModerator)) return false;
    return true;
  });

  return (
    <div className={styles.layout}>
      <aside className={styles.sidebar} aria-label="Навигация админки">
        <Link to="/" className={styles.sidebarBrand}>
          ФПР · Админка
        </Link>
        {visibleNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              isActive ? `${styles.sidebarLink} ${styles.sidebarLinkActive}` : styles.sidebarLink
            }
          >
            {item.label}
          </NavLink>
        ))}
        <div className={styles.sidebarFooter}>
          <span>
            {user.full_name} · {user.roles.join(', ')}
          </span>
          <button
            type="button"
            className={styles.sidebarLink}
            style={{ textAlign: 'left', background: 'none', border: 'none', cursor: 'pointer' }}
            onClick={() => logout.mutate()}
          >
            Выйти
          </button>
        </div>
      </aside>
      <main className={styles.content}>
        <Suspense fallback={<Spinner />}>
          <Outlet />
        </Suspense>
      </main>
    </div>
  );
};

export default AdminLayout;
