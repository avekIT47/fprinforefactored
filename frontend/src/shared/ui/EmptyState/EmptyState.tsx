import React from 'react';
import styles from './EmptyState.module.css';

interface EmptyStateProps {
  title: string;
  hint?: string;
  children?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ title, hint, children }) => (
  <div className={styles.wrap}>
    <h3 className={styles.title}>{title}</h3>
    {hint && <p className={styles.hint}>{hint}</p>}
    {children}
  </div>
);

export default EmptyState;
