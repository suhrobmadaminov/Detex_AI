import { Sparkles, Download, Share2, Plus } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { cn } from '@/utils/helpers';

interface QuickActionsProps {
  onHumanize?: () => void;
  onDownload?: () => void;
  onShare?: () => void;
  onNewScan?: () => void;
  className?: string;
}

export function QuickActions({ onHumanize, onDownload, onShare, onNewScan, className }: QuickActionsProps) {
  return (
    <div className={cn('flex flex-wrap items-center gap-3', className)}>
      {onHumanize && (
        <Button variant="primary" size="sm" leftIcon={<Sparkles size={14} />} onClick={onHumanize}>
          Humanize
        </Button>
      )}
      {onDownload && (
        <Button variant="outline" size="sm" leftIcon={<Download size={14} />} onClick={onDownload}>
          Download PDF
        </Button>
      )}
      {onShare && (
        <Button variant="outline" size="sm" leftIcon={<Share2 size={14} />} onClick={onShare}>
          Share
        </Button>
      )}
      {onNewScan && (
        <Button variant="ghost" size="sm" leftIcon={<Plus size={14} />} onClick={onNewScan}>
          New Scan
        </Button>
      )}
    </div>
  );
}
