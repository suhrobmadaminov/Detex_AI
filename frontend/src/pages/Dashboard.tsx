import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { ScanSearch, Sparkles, BarChart3, Clock, TrendingUp } from 'lucide-react';
import { Button } from '@/components/common/Button';

import { ROUTES } from '@/utils/constants';

interface DashboardStats {
  scans_today: number;
  scans_limit: number;
  words_this_month: number;
  words_limit: number;
  ai_detected: number;
  avg_processing_ms: number;
}

export default function Dashboard() {
  const { t } = useTranslation();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function fetchStats() {
      try {
        const response = await fetch('/api/v1/dashboard/stats/');
        if (!response.ok) throw new Error('Failed to load stats');
        const data = await response.json();
        if (!cancelled) {
          setStats(data);
          setStatsError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setStatsError(err instanceof Error ? err.message : 'Failed to load stats');
        }
      } finally {
        if (!cancelled) setStatsLoading(false);
      }
    }
    fetchStats();
    return () => { cancelled = true; };
  }, []);

  const formatProcessingTime = (ms: number) => {
    if (ms < 1000) return `${ms}ms`;
    return `${(ms / 1000).toFixed(1)}s`;
  };

  const formatWordLimit = (limit: number) => {
    if (limit >= 1000) return `/${(limit / 1000).toFixed(0)}K`;
    return `/${limit}`;
  };

  const statCards = stats
    ? [
        { label: t('dashboard.scansToday'), value: String(stats.scans_today), limit: `/${stats.scans_limit}`, icon: ScanSearch, color: 'text-primary-600' },
        { label: t('dashboard.wordsThisMonth'), value: String(stats.words_this_month), limit: formatWordLimit(stats.words_limit), icon: BarChart3, color: 'text-green-600' },
        { label: 'AI Detected', value: String(stats.ai_detected), limit: '', icon: TrendingUp, color: 'text-red-500' },
        { label: 'Avg. Processing', value: formatProcessingTime(stats.avg_processing_ms), limit: '', icon: Clock, color: 'text-blue-600' },
      ]
    : null;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">{t('dashboard.title')}</h1>
          <p className="mt-1 text-sm text-text-muted">{t('dashboard.welcome')}</p>
        </div>
        <Link to={ROUTES.SCAN}>
          <Button leftIcon={<ScanSearch size={16} />}>New Scan</Button>
        </Link>
      </div>

      {/* Stats Cards */}
      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {statsLoading && !statsError
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="animate-pulse rounded-xl border border-border bg-surface p-5">
                <div className="flex items-center justify-between">
                  <div className="h-5 w-5 rounded bg-gray-200 dark:bg-gray-700" />
                  <div className="h-3 w-8 rounded bg-gray-200 dark:bg-gray-700" />
                </div>
                <div className="mt-3 h-7 w-16 rounded bg-gray-200 dark:bg-gray-700" />
                <div className="mt-1 h-3 w-24 rounded bg-gray-200 dark:bg-gray-700" />
              </div>
            ))
          : statsError
            ? (
              <div className="col-span-full rounded-xl border border-red-200 bg-red-50 p-5 text-center text-sm text-red-600 dark:border-red-800 dark:bg-red-900/20 dark:text-red-400">
                {statsError}
              </div>
            )
            : statCards?.map((stat) => (
              <div
                key={stat.label}
                className="rounded-xl border border-border bg-surface p-5"
              >
                <div className="flex items-center justify-between">
                  <stat.icon size={20} className={stat.color} />
                  <span className="text-xs text-text-muted">{stat.limit}</span>
                </div>
                <div className="mt-3 text-2xl font-bold text-text-primary">{stat.value}</div>
                <div className="mt-1 text-xs text-text-muted">{stat.label}</div>
              </div>
            ))}
      </div>

      {/* Quick Actions */}
      <div className="mb-8">
        <h2 className="mb-4 text-lg font-semibold text-text-primary">
          {t('dashboard.quickActions')}
        </h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <Link
            to={ROUTES.SCAN}
            className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 transition-shadow hover:shadow-md"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-100">
              <ScanSearch size={20} className="text-primary-600" />
            </div>
            <div>
              <div className="text-sm font-medium text-text-primary">Scan Text</div>
              <div className="text-xs text-text-muted">Detect AI content</div>
            </div>
          </Link>
          <Link
            to="/humanize"
            className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 transition-shadow hover:shadow-md"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-purple-100">
              <Sparkles size={20} className="text-purple-600" />
            </div>
            <div>
              <div className="text-sm font-medium text-text-primary">Humanize</div>
              <div className="text-xs text-text-muted">Make text undetectable</div>
            </div>
          </Link>
          <Link
            to={ROUTES.PRICING}
            className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 transition-shadow hover:shadow-md"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-100">
              <TrendingUp size={20} className="text-green-600" />
            </div>
            <div>
              <div className="text-sm font-medium text-text-primary">Upgrade Plan</div>
              <div className="text-xs text-text-muted">Get unlimited scans</div>
            </div>
          </Link>
        </div>
      </div>

      {/* Recent Scans */}
      <div>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-text-primary">
            {t('dashboard.recentScans')}
          </h2>
          <Button variant="ghost" size="sm">
            {t('dashboard.viewAll')}
          </Button>
        </div>

        <div className="rounded-xl border border-border bg-surface">
          <div className="flex min-h-[200px] flex-col items-center justify-center p-8 text-center">
            <ScanSearch size={40} className="mb-3 text-text-muted" />
            <p className="text-sm text-text-muted">
              No scans yet. Start scanning text to see your history here.
            </p>
            <Link to={ROUTES.SCAN} className="mt-4">
              <Button size="sm">Start Your First Scan</Button>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
