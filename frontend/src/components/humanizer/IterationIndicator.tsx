import { Loader2 } from 'lucide-react';
import { cn } from '@/utils/helpers';

interface IterationIndicatorProps {
  current: number;
  total: number;
  isProcessing?: boolean;
  className?: string;
}

export function IterationIndicator({
  current,
  total,
  isProcessing = false,
  className,
}: IterationIndicatorProps) {
  const progress = (current / total) * 100;

  return (
    <div className={cn('flex items-center gap-3', className)}>
      {isProcessing && <Loader2 size={16} className="animate-spin text-primary-600" />}
      <div className="flex-1">
        <div className="mb-1 flex items-center justify-between text-xs">
          <span className="font-medium text-text-primary">
            Iteration {current}/{total}
          </span>
          <span className="text-text-muted">{progress.toFixed(0)}%</span>
        </div>
        <div className="h-1.5 w-full rounded-full bg-gray-200 dark:bg-gray-700">
          <div
            className="h-1.5 rounded-full bg-primary-600 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>
    </div>
  );
}
