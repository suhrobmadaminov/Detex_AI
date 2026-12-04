import { UsageBar } from './UsageBar';
import { Card } from '@/components/common/Card';
import type { Usage, Plan } from '@/api/types';
import { cn } from '@/utils/helpers';

interface UsageDashboardProps {
  usage: Usage;
  plan: Plan;
  className?: string;
}

export function UsageDashboard({ usage, plan, className }: UsageDashboardProps) {
  return (
    <Card className={cn(className)}>
      <h3 className="mb-4 text-sm font-semibold text-text-primary">Usage Overview</h3>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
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

      <div className="mt-4 text-xs text-text-muted">
        Usage resets: Daily limits at midnight UTC, monthly limits on {new Date(usage.reset_date).toLocaleDateString('en-US', { month: 'long', day: 'numeric' })}
      </div>
    </Card>
  );
}
