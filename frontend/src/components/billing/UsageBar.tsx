import { ProgressBar } from '@/components/common/ProgressBar';
import { formatNumber } from '@/utils/formatters';

interface UsageBarProps {
  label: string;
  used: number;
  limit: number;
  className?: string;
}

export function UsageBar({ label, used, limit, className }: UsageBarProps) {
  const isUnlimited = limit === -1;
  const percentage = isUnlimited ? 0 : (used / Math.max(1, limit)) * 100;
  const color = percentage > 90 ? 'ai' : percentage > 70 ? 'mixed' : 'primary';

  return (
    <div className={className}>
      <div className="mb-1 flex items-center justify-between text-xs text-text-muted">
        <span>{label}</span>
        <span>
          {formatNumber(used)} / {isUnlimited ? '∞' : formatNumber(limit)}
        </span>
      </div>
      <ProgressBar
        value={isUnlimited ? 0 : used}
        max={isUnlimited ? 1 : limit}
        color={color}
        size="sm"
      />
    </div>
  );
}
