import { ScanSearch, FileSearch, CheckCircle } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { useScanStore } from '@/store/useScanStore';
import { formatRelativeTime } from '@/utils/formatters';
import { cn } from '@/utils/helpers';

interface RecentActivityProps {
  className?: string;
}

const typeIcons: Record<string, React.ElementType> = {
  text: ScanSearch,
  file: FileSearch,
  url: ScanSearch,
};

export function RecentActivity({ className }: RecentActivityProps) {
  const scanHistory = useScanStore((s) => s.scanHistory);
  const recentScans = scanHistory.slice(0, 10);

  return (
    <Card className={cn(className)}>
      <h3 className="mb-4 text-sm font-semibold text-text-primary">Recent Activity</h3>

      {recentScans.length === 0 ? (
        <p className="py-8 text-center text-sm text-text-muted">No recent activity</p>
      ) : (
        <div className="space-y-3">
          {recentScans.map((scan) => {
            const Icon = typeIcons[scan.scan_type] ?? ScanSearch;
            return (
              <div key={scan.id} className="flex items-start gap-3">
                <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary-100">
                  <Icon size={14} className="text-primary-600" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm text-text-primary">
                    {scan.scan_type.charAt(0).toUpperCase() + scan.scan_type.slice(1)} scan
                    {scan.original_filename && (
                      <span className="ml-1 text-text-muted">- {scan.original_filename}</span>
                    )}
                  </p>
                  <div className="flex items-center gap-2 text-xs text-text-muted">
                    <span>{formatRelativeTime(scan.created_at)}</span>
                    <span>{scan.word_count} words</span>
                    {scan.status === 'completed' && (
                      <CheckCircle size={12} className="text-human" />
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}
