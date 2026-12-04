import { Check } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import type { Plan, BillingPeriod } from '@/api/types';
import { cn } from '@/utils/helpers';

interface PlanCardProps {
  plan: Plan;
  billingPeriod: BillingPeriod;
  isCurrent?: boolean;
  onSelect: () => void;
  isLoading?: boolean;
  className?: string;
}

export function PlanCard({
  plan,
  billingPeriod,
  isCurrent = false,
  onSelect,
  isLoading = false,
  className,
}: PlanCardProps) {
  const price = billingPeriod === 'yearly' ? plan.price_yearly : plan.price_monthly;
  const monthlyPrice = billingPeriod === 'yearly' ? price / 12 : price;
  const isPopular = plan.name === 'pro';

  const features: string[] = [
    `${plan.scans_per_day} scans/day`,
    `${plan.words_per_month.toLocaleString()} words/month`,
    `${plan.max_file_size_mb}MB max file size`,
    ...(plan.has_humanizer ? ['AI Humanizer'] : []),
    ...(plan.has_media_analysis ? ['Media Analysis'] : []),
    ...(plan.has_api_access ? ['API Access'] : []),
    ...(plan.has_priority_support ? ['Priority Support'] : []),
  ];

  return (
    <Card
      className={cn(
        'relative flex flex-col',
        isPopular && 'border-primary-500 ring-1 ring-primary-500',
        className,
      )}
    >
      {isPopular && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2">
          <Badge variant="info">Most Popular</Badge>
        </div>
      )}

      <div className="mb-4">
        <h3 className="text-lg font-semibold text-text-primary">{plan.display_name}</h3>
        <p className="mt-1 text-xs text-text-muted">{plan.description}</p>
      </div>

      <div className="mb-6">
        <div className="flex items-baseline gap-1">
          <span className="text-3xl font-bold text-text-primary">
            ${monthlyPrice.toFixed(0)}
          </span>
          <span className="text-sm text-text-muted">/mo</span>
        </div>
        {billingPeriod === 'yearly' && (
          <p className="mt-1 text-xs text-text-muted">
            ${price.toFixed(0)} billed yearly
          </p>
        )}
      </div>

      <ul className="mb-6 flex-1 space-y-2">
        {features.map((feature) => (
          <li key={feature} className="flex items-center gap-2 text-sm text-text-secondary">
            <Check size={14} className="shrink-0 text-human" />
            {feature}
          </li>
        ))}
      </ul>

      <Button
        variant={isCurrent ? 'secondary' : isPopular ? 'primary' : 'outline'}
        fullWidth
        onClick={onSelect}
        disabled={isCurrent}
        isLoading={isLoading}
      >
        {isCurrent ? 'Current Plan' : 'Get Started'}
      </Button>
    </Card>
  );
}
