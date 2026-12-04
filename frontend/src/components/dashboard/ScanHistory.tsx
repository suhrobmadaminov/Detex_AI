import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Eye } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { Select } from '@/components/common/Select';
import { Skeleton } from '@/components/common/Skeleton';

import { getScans } from '@/api/detection';
import { formatDate, formatRelativeTime } from '@/utils/formatters';
import type { ScanType, ScanStatus } from '@/api/types';
import { cn } from '@/utils/helpers';

interface ScanHistoryProps {
  className?: string;
}

export function ScanHistory({ className }: ScanHistoryProps) {
  const [page, setPage] = useState(1);
  const [scanType, setScanType] = useState<ScanType | ''>('');
  const [status, setStatus] = useState<ScanStatus | ''>('');

  const { data, isLoading } = useQuery({
    queryKey: ['scans', page, scanType, status],
    queryFn: () =>
      getScans({
        page,
        page_size: 10,
        ...(scanType && { scan_type: scanType as ScanType }),
        ...(status && { status: status as ScanStatus }),
      }),
  });

  return (
    <Card padding="none" className={cn(className)}>
      {/* Header with filters */}
      <div className="flex flex-col gap-3 border-b border-border px-6 py-3 sm:flex-row sm:items-center sm:justify-between">
        <h3 className="text-sm font-semibold text-text-primary">Scan History</h3>
        <div className="flex gap-2">
          <Select
            options={[
              { value: '', label: 'All types' },
              { value: 'text', label: 'Text' },
              { value: 'file', label: 'File' },
              { value: 'url', label: 'URL' },
            ]}
            value={scanType}
            onChange={(e) => { setScanType(e.target.value as ScanType | ''); setPage(1); }}
            className="w-28"
          />
          <Select
            options={[
              { value: '', label: 'All status' },
              { value: 'completed', label: 'Completed' },
              { value: 'processing', label: 'Processing' },
              { value: 'pending', label: 'Pending' },
              { value: 'failed', label: 'Failed' },
            ]}
            value={status}
            onChange={(e) => { setStatus(e.target.value as ScanStatus | ''); setPage(1); }}
            className="w-32"
          />
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        {isLoading ? (
          <div className="space-y-3 p-6">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} height={40} />
            ))}
          </div>
        ) : (
          <table className="w-full">
            <thead>
              <tr className="border-b border-border text-left text-xs text-text-muted">
                <th className="px-6 py-3 font-medium">Date</th>
                <th className="px-6 py-3 font-medium">Type</th>
                <th className="px-6 py-3 font-medium">Words</th>
                <th className="px-6 py-3 font-medium">Status</th>
                <th className="px-6 py-3 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {data?.results.map((scan) => (
                <tr key={scan.id} className="border-b border-border last:border-0 hover:bg-gray-50 dark:hover:bg-gray-800/50">
                  <td className="px-6 py-3 text-sm text-text-primary">
                    <span title={formatDate(scan.created_at)}>
                      {formatRelativeTime(scan.created_at)}
                    </span>
                  </td>
                  <td className="px-6 py-3">
                    <Badge variant="default">{scan.scan_type}</Badge>
                  </td>
                  <td className="px-6 py-3 text-sm text-text-secondary">
                    {scan.word_count.toLocaleString()}
                  </td>
                  <td className="px-6 py-3">
                    <Badge variant={
                      scan.status === 'completed' ? 'success' :
                      scan.status === 'processing' ? 'info' :
                      scan.status === 'failed' ? 'error' : 'default'
                    }>
                      {scan.status}
                    </Badge>
                  </td>
                  <td className="px-6 py-3">
                    <Link to={`/scan/${scan.id}`}>
                      <Button variant="ghost" size="sm" leftIcon={<Eye size={14} />}>
                        View
                      </Button>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {data && data.total_pages > 1 && (
        <div className="flex items-center justify-between border-t border-border px-6 py-3">
          <span className="text-xs text-text-muted">
            Page {data.current_page} of {data.total_pages} ({data.count} total)
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= data.total_pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
