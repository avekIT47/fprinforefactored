import React from 'react';
import styles from './Pagination.module.css';

interface PaginationProps {
  page: number;
  pages: number;
  onChange: (page: number) => void;
}

export const Pagination: React.FC<PaginationProps> = ({ page, pages, onChange }) => {
  if (pages <= 1) return null;
  const visible: number[] = [];
  for (let p = Math.max(1, page - 2); p <= Math.min(pages, page + 2); p += 1) visible.push(p);
  return (
    <nav className={styles.nav} aria-label="Постраничная навигация">
      <button
        type="button"
        className={styles.btn}
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        ← Назад
      </button>
      {visible[0] > 1 && <span className={styles.dots}>…</span>}
      {visible.map((p) => (
        <button
          key={p}
          type="button"
          className={p === page ? `${styles.btn} ${styles.active}` : styles.btn}
          aria-current={p === page ? 'page' : undefined}
          onClick={() => onChange(p)}
        >
          {p}
        </button>
      ))}
      {visible[visible.length - 1] < pages && <span className={styles.dots}>…</span>}
      <button
        type="button"
        className={styles.btn}
        disabled={page >= pages}
        onClick={() => onChange(page + 1)}
      >
        Вперёд →
      </button>
    </nav>
  );
};

export default Pagination;
