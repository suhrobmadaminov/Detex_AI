import { cn } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';

interface AIScoreGaugeProps {
  score: number;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
  className?: string;
}

const sizeConfig = {
  sm: { circle: 'h-20 w-20 border-4', text: 'text-lg' },
  md: { circle: 'h-32 w-32 border-[6px]', text: 'text-3xl' },
  lg: { circle: 'h-40 w-40 border-8', text: 'text-4xl' },
};

function getColor(score: number): string {
  if (score <= 30) return 'border-human text-human';
  if (score <= 50) return 'border-mixed text-mixed';
  if (score <= 70) return 'border-orange-500 text-orange-500';
  return 'border-ai text-ai';
}

export function AIScoreGauge({ score, size = 'md', label = 'AI Probability', className }: AIScoreGaugeProps) {
  const config = sizeConfig[size];
  const colorClass = getColor(score);

  return (
    <div className={cn('flex flex-col items-center', className)}>
      <div className={cn('flex items-center justify-center rounded-full', config.circle, colorClass)}>
        <span className={cn('font-bold', config.text)}>
          {formatPercentage(score, 0)}
        </span>
      </div>
      <p className="mt-2 text-sm text-text-muted">{label}</p>
    </div>
  );
}
