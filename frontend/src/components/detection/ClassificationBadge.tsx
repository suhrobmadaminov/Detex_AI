import { Badge } from '@/components/common/Badge';
import { CLASSIFICATION_LABELS } from '@/utils/constants';

interface ClassificationBadgeProps {
  classification: string;
  className?: string;
}

const variantMap: Record<string, 'human' | 'ai' | 'mixed' | 'paraphrased' | 'default'> = {
  human: 'human',
  ai: 'ai',
  mixed: 'mixed',
  ai_paraphrased: 'paraphrased',
};

export function ClassificationBadge({ classification, className }: ClassificationBadgeProps) {
  const variant = variantMap[classification] || 'default';
  const label = CLASSIFICATION_LABELS[classification] || classification;

  return (
    <Badge variant={variant} className={className}>
      {label}
    </Badge>
  );
}
