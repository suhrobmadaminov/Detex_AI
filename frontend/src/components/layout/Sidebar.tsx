import { Link, useLocation } from 'react-router-dom';
import {
  ScanSearch,
  Sparkles,
  Video,
  FileSearch,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Crown,
} from 'lucide-react';
import { cn } from '@/utils/helpers';
import { useUIStore } from '@/store/useUIStore';
import { useBillingStore } from '@/store/useBillingStore';
import { ProgressBar } from '@/components/common/ProgressBar';
import { Button } from '@/components/common/Button';
import { ROUTES } from '@/utils/constants';

interface NavItem {
  to: string;
  label: string;
  icon: React.ElementType;
}

const navItems: NavItem[] = [
  { to: ROUTES.SCAN, label: 'Scanner', icon: ScanSearch },
  { to: ROUTES.HUMANIZE, label: 'Humanizer', icon: Sparkles },
  { to: ROUTES.MEDIA, label: 'Media', icon: Video },
  { to: ROUTES.PLAGIARISM, label: 'Plagiarism', icon: FileSearch },
  { to: ROUTES.OPTIMIZER, label: 'Optimizer', icon: BarChart3 },
];

export function Sidebar() {
  const location = useLocation();
  const sidebarOpen = useUIStore((s) => s.sidebarOpen);
  const toggleSidebar = useUIStore((s) => s.toggleSidebar);
  const usage = useBillingStore((s) => s.usage);
  const plan = useBillingStore((s) => s.currentPlan);

  const scansPercent = usage && plan
    ? (usage.scans_today / Math.max(1, plan.scans_per_day)) * 100
    : 0;

  return (
    <aside
      className={cn(
        'hidden h-[calc(100vh-4rem)] flex-col border-r border-border bg-surface transition-all duration-300 md:flex',
        sidebarOpen ? 'w-64' : 'w-16',
      )}
    >
      {/* Navigation */}
      <nav className="flex-1 space-y-1 px-2 py-4">
        {navItems.map((item) => {
          const isActive = location.pathname.startsWith(item.to);
          return (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary-50 text-primary-700 dark:bg-primary-900/20 dark:text-primary-400'
                  : 'text-text-secondary hover:bg-gray-100 hover:text-text-primary dark:hover:bg-gray-800',
              )}
              title={!sidebarOpen ? item.label : undefined}
            >
              <item.icon size={20} className="shrink-0" />
              {sidebarOpen && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Usage & Upgrade */}
      {sidebarOpen && (
        <div className="border-t border-border px-3 py-4">
          {usage && plan && (
            <div className="mb-3">
              <div className="mb-1 flex items-center justify-between text-xs text-text-muted">
                <span>Daily Scans</span>
                <span>{usage.scans_today} / {plan.scans_per_day}</span>
              </div>
              <ProgressBar
                value={usage.scans_today}
                max={plan.scans_per_day}
                color={scansPercent > 90 ? 'ai' : scansPercent > 70 ? 'mixed' : 'primary'}
                size="sm"
              />
            </div>
          )}

          <Link to={ROUTES.PRICING}>
            <Button variant="outline" size="sm" fullWidth leftIcon={<Crown size={14} />}>
              Upgrade
            </Button>
          </Link>
        </div>
      )}

      {/* Collapse toggle */}
      <button
        onClick={toggleSidebar}
        className="flex items-center justify-center border-t border-border py-3 text-text-muted hover:text-text-primary"
        aria-label={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
      >
        {sidebarOpen ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
      </button>
    </aside>
  );
}
