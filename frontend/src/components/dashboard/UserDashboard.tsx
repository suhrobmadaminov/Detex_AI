import { ScanSearch, Sparkles, FileSearch, BarChart3 } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { QuickActions } from './QuickActions';
import { RecentActivity } from './RecentActivity';
import { UsageStats } from './UsageStats';
import { useAuthStore } from '@/store/useAuthStore';
import { useBillingStore } from '@/store/useBillingStore';
import { cn } from '@/utils/helpers';

interface UserDashboardProps {
  className?: string;
}

interface StatCard {
  label: string;
  value: string | number;
  icon: React.ElementType;
  color: string;
}

export function UserDashboard({ className }: UserDashboardProps) {
  const user = useAuthStore((s) => s.user);
  const usage = useBillingStore((s) => s.usage);

  const stats: StatCard[] = [
    {
      label: 'Total Scans',
      value: user?.total_scans ?? 0,
      icon: ScanSearch,
      color: 'text-primary-600 bg-primary-100',
    },
    {
      label: 'Humanizations',
      value: user?.total_humanizations ?? 0,
      icon: Sparkles,
      color: 'text-human bg-human-light',
    },
    {
      label: 'Scans Today',
      value: usage?.scans_today ?? 0,
      icon: FileSearch,
      color: 'text-mixed bg-mixed-light',
    },
    {
      label: 'Words This Month',
      value: (usage?.words_this_month ?? 0).toLocaleString(),
      icon: BarChart3,
      color: 'text-paraphrased bg-paraphrased-light',
    },
  ];

  return (
    <div className={cn('space-y-6', className)}>
      {/* Welcome */}
      <div>
        <h1 className="text-xl font-semibold text-text-primary">
          Welcome back, {user?.full_name || user?.username || 'User'}
        </h1>
        <p className="mt-1 text-sm text-text-muted">
          Here is an overview of your account activity.
        </p>
      </div>

      {/* Stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.label} padding="sm">
            <div className="flex items-center gap-3">
              <div className={cn('flex h-10 w-10 items-center justify-center rounded-lg', stat.color)}>
                <stat.icon size={20} />
              </div>
              <div>
                <p className="text-xs text-text-muted">{stat.label}</p>
                <p className="text-lg font-semibold text-text-primary">{stat.value}</p>
              </div>
            </div>
          </Card>
        ))}
      </div>

      {/* Quick actions */}
      <QuickActions />

      {/* Usage stats & Recent activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <UsageStats />
        <RecentActivity />
      </div>
    </div>
  );
}
