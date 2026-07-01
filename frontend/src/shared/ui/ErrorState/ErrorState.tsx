import React from 'react';
import { Button } from '@/shared/ui/Button/Button';
import styles from './ErrorState.module.css';

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'Не удалось загрузить данные',
  message = 'Проверьте соединение и попробуйте ещё раз.',
  onRetry,
}) => (
  <div className={styles.wrap} role="alert">
    <h3 className={styles.title}>{title}</h3>
    <p className={styles.message}>{message}</p>
    {onRetry && (
      <Button variant="ghost" size="sm" onClick={onRetry}>
        Повторить
      </Button>
    )}
  </div>
);

export default ErrorState;
