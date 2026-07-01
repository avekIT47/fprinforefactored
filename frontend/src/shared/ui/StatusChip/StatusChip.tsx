import React from 'react';
import type { DataStatus } from '@/shared/api/types';
import styles from './StatusChip.module.css';

const LABELS: Record<DataStatus, string> = {
  confirmed: 'Подтверждено',
  needs_review: 'Требует проверки',
  missing: 'Нет данных',
};

export const StatusChip: React.FC<{ status: DataStatus }> = ({ status }) => (
  <span className={`${styles.chip} ${styles[status]}`}>{LABELS[status]}</span>
);

export default StatusChip;
