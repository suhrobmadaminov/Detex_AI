import { cn } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';

interface HumanScorePreviewProps {
  score: number;
  className?: string;
}

export function HumanScorePreview({ score, className }: HumanScorePreviewProps) {
  const circumference = 2 * Math.PI * 45;
  const offset = circumference - (score / 100) * circumference;

  const color = score >= 80 ? 'text-human' : score >= 50 ? 'text-mixed' : 'text-ai';
  const strokeColor = score >= 80 ? 'stroke-human' : score >= 50 ? 'stroke-mixed' : 'stroke-ai';

  return (
    <div className={cn('flex flex-col items-center', className)}>
      <div className="relative h-32 w-32">
        <svg className="h-32 w-32 -rotate-90" viewBox="0 0 100 100">
          <circle
            cx="50"
            cy="50"
            r="45"
            fill="none"
            stroke="currentColor"
            strokeWidth="6"
            className="text-gray-200 dark:text-gray-700"
          />
          <circle
            cx="50"
            cy="50"
            r="45"
            fill="none"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className={cn('transition-all duration-1000', strokeColor)}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={cn('text-2xl font-bold', color)}>
            {formatPercentage(score, 0)}
          </span>
        </div>
      </div>
      <p className="mt-2 text-sm font-medium text-text-muted">Human Score</p>
    </div>
  );
}
