import { useNavigate } from 'react-router-dom';
import { ScanSearch, Sparkles, Video, FileSearch } from 'lucide-react';

import { Card } from '@/components/common/Card';
import { ROUTES } from '@/utils/constants';
import { cn } from '@/utils/helpers';

interface QuickActionsProps {
  className?: string;
}

export function QuickActions({ className }: QuickActionsProps) {
  const navigate = useNavigate();

  const actions = [
    { label: 'New Scan', icon: ScanSearch, route: ROUTES.SCAN, color: 'text-primary-600' },
    { label: 'Humanize', icon: Sparkles, route: ROUTES.HUMANIZE, color: 'text-human' },
    { label: 'Media Analysis', icon: Video, route: ROUTES.MEDIA, color: 'text-mixed' },
    { label: 'Plagiarism Check', icon: FileSearch, route: ROUTES.PLAGIARISM, color: 'text-paraphrased' },
  ];

  return (
    <Card className={cn(className)}>
      <h3 className="mb-3 text-sm font-semibold text-text-primary">Quick Actions</h3>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {actions.map((action) => (
          <button
            key={action.label}
            onClick={() => navigate(action.route)}
            className="flex flex-col items-center gap-2 rounded-lg border border-border p-4 transition-colors hover:bg-gray-50 dark:hover:bg-gray-800"
          >
            <action.icon size={24} className={action.color} />
            <span className="text-xs font-medium text-text-secondary">{action.label}</span>
          </button>
        ))}
      </div>
    </Card>
  );
}
