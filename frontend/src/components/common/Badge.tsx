import { type ReactNode } from 'react';
import { cn } from '@/utils/helpers';

type BadgeVariant = 'default' | 'human' | 'ai' | 'mixed' | 'paraphrased' | 'success' | 'warning' | 'error' | 'info';

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}

const variantStyles: Record<BadgeVariant, string> = {
  default: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300',
  human: 'bg-human-light text-human-dark',
  ai: 'bg-ai-light text-ai-dark',
  mixed: 'bg-mixed-light text-mixed-dark',
  paraphrased: 'bg-paraphrased-light text-paraphrased-dark',
  success: 'bg-green-100 text-green-700',
  warning: 'bg-yellow-100 text-yellow-700',
  error: 'bg-red-100 text-red-700',
  info: 'bg-blue-100 text-blue-700',
};

export function Badge({ variant = 'default', children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
        variantStyles[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
