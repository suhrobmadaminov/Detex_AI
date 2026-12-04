import { ExternalLink } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import type { SourceMatch as SourceMatchType } from '@/api/plagiarism';
import { cn } from '@/utils/helpers';

interface SourceMatchProps {
  source: SourceMatchType;
  className?: string;
}

export function SourceMatch({ source, className }: SourceMatchProps) {
  const severity =
    source.similarity_percent > 70
      ? 'error'
      : source.similarity_percent > 40
        ? 'warning'
        : 'info';

  return (
    <Card className={cn(className)} padding="sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="mb-1 flex items-center gap-2">
            <h4 className="truncate text-sm font-medium text-text-primary">{source.title}</h4>
            <Badge variant={severity}>{source.similarity_percent.toFixed(0)}%</Badge>
          </div>
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="mb-2 flex items-center gap-1 text-xs text-primary-600 hover:underline"
          >
            {source.url}
            <ExternalLink size={10} />
          </a>
          <div className="rounded bg-background p-3 text-xs leading-relaxed text-text-secondary">
            <span className="font-medium">Matched: </span>
            <span className="bg-yellow-100 dark:bg-yellow-900/30">{source.matched_text}</span>
          </div>
        </div>
      </div>
    </Card>
  );
}
