import { Card } from '@/components/common/Card';
import { UsageBar } from '@/components/billing/UsageBar';
import { useBillingStore } from '@/store/useBillingStore';
import { cn } from '@/utils/helpers';

interface UsageStatsProps {
  className?: string;
}

export function UsageStats({ className }: UsageStatsProps) {
  const usage = useBillingStore((s) => s.usage);
  const plan = useBillingStore((s) => s.currentPlan);

  if (!usage || !plan) {
    return (
      <Card className={cn(className)}>
        <h3 className="mb-4 text-sm font-semibold text-text-primary">Usage Statistics</h3>
        <p className="text-sm text-text-muted">No usage data available</p>
      </Card>
    );
  }

  return (
    <Card className={cn(className)}>
      <h3 className="mb-4 text-sm font-semibold text-text-primary">Usage Statistics</h3>

      <div className="space-y-4">
        <UsageBar
          label="Daily Scans"
          used={usage.scans_today}
          limit={plan.scans_per_day}
        />
        <UsageBar
          label="Monthly Words"
          used={usage.words_this_month}
          limit={plan.words_per_month}
        />
        <UsageBar
          label="Daily Humanizations"
          used={usage.humanizations_today}
          limit={usage.humanizations_limit_daily}
        />
      </div>

      <p className="mt-4 text-xs text-text-muted">
        Current plan: <span className="font-medium text-text-primary">{plan.display_name}</span>
      </p>
    </Card>
  );
}
