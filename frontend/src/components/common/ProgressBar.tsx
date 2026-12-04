import { cn } from '@/utils/helpers';

interface ProgressBarProps {
  value: number;
  max?: number;
  label?: string;
  showValue?: boolean;
  color?: 'primary' | 'human' | 'ai' | 'mixed';
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const colorStyles = {
  primary: 'bg-primary-600',
  human: 'bg-human',
  ai: 'bg-ai',
  mixed: 'bg-mixed',
};

const sizeStyles = {
  sm: 'h-1.5',
  md: 'h-2.5',
  lg: 'h-4',
};

export function ProgressBar({
  value,
  max = 100,
  label,
  showValue = false,
  color = 'primary',
  size = 'md',
  className,
}: ProgressBarProps) {
  const percentage = Math.min(100, (value / max) * 100);

  return (
    <div className={className}>
      {(label || showValue) && (
        <div className="mb-1 flex items-center justify-between text-xs text-text-muted">
          {label && <span>{label}</span>}
          {showValue && <span>{value.toLocaleString()} / {max.toLocaleString()}</span>}
        </div>
      )}
      <div className={cn('w-full rounded-full bg-gray-200 dark:bg-gray-700', sizeStyles[size])}>
        <div
          className={cn('rounded-full transition-all duration-500', colorStyles[color], sizeStyles[size])}
          style={{ width: `${percentage}%` }}
          role="progressbar"
          aria-valuenow={value}
          aria-valuemin={0}
          aria-valuemax={max}
        />
      </div>
    </div>
  );
}
