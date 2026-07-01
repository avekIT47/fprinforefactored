import React from 'react';
import styles from './Spinner.module.css';

export const Spinner: React.FC<{ label?: string }> = ({ label = 'Загрузка…' }) => (
  <div className={styles.wrap} role="status" aria-live="polite">
    <span className={styles.spinner} aria-hidden="true" />
    <span className={styles.label}>{label}</span>
  </div>
);

export default Spinner;
