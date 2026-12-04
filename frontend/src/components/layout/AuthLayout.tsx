import { type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ScanSearch } from 'lucide-react';
import { cn } from '@/utils/helpers';

interface AuthLayoutProps {
  children: ReactNode;
  title?: string;
  subtitle?: string;
  className?: string;
}

export function AuthLayout({ children, title, subtitle, className }: AuthLayoutProps) {
  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      {/* Background pattern */}
      <div className="absolute inset-0 -z-10 overflow-hidden">
        <div className="absolute -top-40 right-0 h-80 w-80 rounded-full bg-primary-100 opacity-30 blur-3xl" />
        <div className="absolute -bottom-40 left-0 h-80 w-80 rounded-full bg-primary-200 opacity-20 blur-3xl" />
      </div>

      <div className={cn('w-full max-w-md', className)}>
        {/* Logo */}
        <div className="mb-8 flex flex-col items-center">
          <Link to="/" className="mb-4 flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-600">
              <ScanSearch size={22} className="text-white" />
            </div>
            <span className="text-2xl font-bold text-text-primary">Detex</span>
          </Link>
          {title && (
            <h1 className="text-xl font-semibold text-text-primary">{title}</h1>
          )}
          {subtitle && (
            <p className="mt-1 text-sm text-text-muted">{subtitle}</p>
          )}
        </div>

        {/* Card */}
        <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8">
          {children}
        </div>
      </div>
    </div>
  );
}
