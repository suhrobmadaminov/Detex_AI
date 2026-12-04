import { Badge } from '@/components/common/Badge';
import { cn } from '@/utils/helpers';

interface ConfidenceBadgeProps {
  confidence: number;
  className?: string;
}

function getConfidenceLevel(confidence: number): {
  label: string;
  variant: 'success' | 'warning' | 'error';
} {
  if (confidence >= 80) return { label: 'High Confidence', variant: 'success' };
  if (confidence >= 50) return { label: 'Medium Confidence', variant: 'warning' };
  return { label: 'Low Confidence', variant: 'error' };
}

export function ConfidenceBadge({ confidence, className }: ConfidenceBadgeProps) {
  const { label, variant } = getConfidenceLevel(confidence);

  return (
    <Badge variant={variant} className={cn('gap-1', className)}>
      {label} ({confidence.toFixed(0)}%)
    </Badge>
  );
}
