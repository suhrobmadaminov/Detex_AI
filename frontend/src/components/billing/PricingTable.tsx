import { useState } from 'react';
import { PlanCard } from './PlanCard';
import { Toggle } from '@/components/common/Toggle';
import type { Plan } from '@/api/types';
import { cn } from '@/utils/helpers';

interface PricingTableProps {
  plans: Plan[];
  currentPlanId?: string;
  onSelectPlan: (planId: string, billingPeriod: 'monthly' | 'yearly') => void;
  isLoading?: boolean;
  className?: string;
}

export function PricingTable({
  plans,
  currentPlanId,
  onSelectPlan,
  isLoading = false,
  className,
}: PricingTableProps) {
  const [yearly, setYearly] = useState(false);

  const activePlans = plans.filter((p) => p.is_active);

  return (
    <div className={cn(className)}>
      {/* Billing period toggle */}
      <div className="mb-8 flex items-center justify-center gap-3">
        <span className={cn('text-sm font-medium', !yearly ? 'text-text-primary' : 'text-text-muted')}>
          Monthly
        </span>
        <Toggle checked={yearly} onChange={setYearly} />
        <span className={cn('text-sm font-medium', yearly ? 'text-text-primary' : 'text-text-muted')}>
          Yearly
        </span>
        {yearly && (
          <span className="rounded-full bg-human-light px-2 py-0.5 text-xs font-medium text-human-dark">
            Save 20%
          </span>
        )}
      </div>

      {/* Plan cards grid */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {activePlans.map((plan) => (
          <PlanCard
            key={plan.id}
            plan={plan}
            billingPeriod={yearly ? 'yearly' : 'monthly'}
            isCurrent={plan.id === currentPlanId}
            onSelect={() => onSelectPlan(plan.id, yearly ? 'yearly' : 'monthly')}
            isLoading={isLoading}
          />
        ))}
      </div>
    </div>
  );
}
