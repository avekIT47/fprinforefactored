import React from 'react';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends React.Component<React.PropsWithChildren, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: unknown): void {
    console.error('UI error boundary:', error);
  }

  render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <div className="container">
          <ErrorState
            title="Что-то пошло не так"
            message="Перезагрузите страницу. Если ошибка повторяется — сообщите нам."
            onRetry={() => window.location.reload()}
          />
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
