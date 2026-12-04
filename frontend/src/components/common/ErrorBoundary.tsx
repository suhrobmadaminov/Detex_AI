import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Button } from './Button';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    // Report to error tracking service if available (e.g. Sentry)
    if (typeof window !== 'undefined' && (window as Record<string, unknown>).Sentry) {
      const Sentry = (window as Record<string, unknown>).Sentry as {
        captureException: (err: Error, ctx?: Record<string, unknown>) => void;
      };
      Sentry.captureException(error, { extra: { componentStack: errorInfo.componentStack } });
    }
  }

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;

      return (
        <div className="flex min-h-[40vh] flex-col items-center justify-center p-8 text-center">
          <h2 className="text-xl font-bold text-text-primary">Something went wrong</h2>
          <p className="mt-2 text-sm text-text-muted">
            {this.state.error?.message || 'An unexpected error occurred.'}
          </p>
          <Button
            className="mt-4"
            onClick={() => this.setState({ hasError: false, error: null })}
          >
            Try Again
          </Button>
        </div>
      );
    }

    return this.props.children;
  }
}
