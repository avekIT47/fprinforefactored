import React from 'react';
import { Link } from 'react-router-dom';
import { JsonLd } from '@/shared/lib/seo';
import styles from './Breadcrumbs.module.css';

export interface Crumb {
  label: string;
  to?: string;
}

export const Breadcrumbs: React.FC<{ items: Crumb[] }> = ({ items }) => {
  const all: Crumb[] = [{ label: 'Главная', to: '/' }, ...items];
  const origin = typeof window !== 'undefined' ? window.location.origin : '';
  return (
    <nav aria-label="Хлебные крошки" className={styles.nav}>
      <ol className={styles.list}>
        {all.map((crumb, i) => (
          <li key={`${crumb.label}-${i}`} className={styles.item}>
            {crumb.to && i < all.length - 1 ? (
              <Link to={crumb.to} className={styles.link}>
                {crumb.label}
              </Link>
            ) : (
              <span aria-current="page" className={styles.current}>
                {crumb.label}
              </span>
            )}
          </li>
        ))}
      </ol>
      <JsonLd
        data={{
          '@context': 'https://schema.org',
          '@type': 'BreadcrumbList',
          itemListElement: all.map((crumb, i) => ({
            '@type': 'ListItem',
            position: i + 1,
            name: crumb.label,
            ...(crumb.to ? { item: `${origin}${crumb.to}` } : {}),
          })),
        }}
      />
    </nav>
  );
};

export default Breadcrumbs;
