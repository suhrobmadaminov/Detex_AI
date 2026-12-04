import { useState } from 'react';
import { Copy } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { useClipboard } from '@/hooks/useClipboard';
import { cn } from '@/utils/helpers';

type CitationFormat = 'apa' | 'mla' | 'chicago' | 'harvard';

interface Citation {
  title: string;
  url: string;
  author?: string;
  date?: string;
}

interface CitationListProps {
  citations: Citation[];
  className?: string;
}

const formatLabels: Record<CitationFormat, string> = {
  apa: 'APA',
  mla: 'MLA',
  chicago: 'Chicago',
  harvard: 'Harvard',
};

function formatCitation(citation: Citation, format: CitationFormat): string {
  const author = citation.author || 'Unknown Author';
  const date = citation.date || 'n.d.';
  const year = citation.date ? new Date(citation.date).getFullYear().toString() : 'n.d.';

  switch (format) {
    case 'apa':
      return `${author}. (${year}). ${citation.title}. Retrieved from ${citation.url}`;
    case 'mla':
      return `${author}. "${citation.title}." Web. ${date}. <${citation.url}>.`;
    case 'chicago':
      return `${author}. "${citation.title}." Accessed ${date}. ${citation.url}.`;
    case 'harvard':
      return `${author} (${year}) ${citation.title}. Available at: ${citation.url} (Accessed: ${date}).`;
    default:
      return `${author}. ${citation.title}. ${citation.url}`;
  }
}

export function CitationList({ citations, className }: CitationListProps) {
  const [format, setFormat] = useState<CitationFormat>('apa');
  const { copyToClipboard } = useClipboard();

  const allCitations = citations
    .map((c) => formatCitation(c, format))
    .join('\n\n');

  return (
    <Card className={cn(className)}>
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-text-primary">Bibliography</h3>
        <div className="flex items-center gap-2">
          <div className="flex rounded-lg bg-gray-100 p-0.5 dark:bg-gray-800">
            {(Object.keys(formatLabels) as CitationFormat[]).map((f) => (
              <button
                key={f}
                onClick={() => setFormat(f)}
                className={cn(
                  'rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
                  format === f
                    ? 'bg-surface text-text-primary shadow-sm'
                    : 'text-text-muted hover:text-text-secondary',
                )}
              >
                {formatLabels[f]}
              </button>
            ))}
          </div>
          <Button
            variant="ghost"
            size="sm"
            leftIcon={<Copy size={14} />}
            onClick={() => copyToClipboard(allCitations)}
          >
            Copy All
          </Button>
        </div>
      </div>

      <ol className="space-y-3">
        {citations.map((citation, i) => (
          <li key={i} className="text-sm leading-relaxed text-text-secondary">
            <span className="mr-1 font-medium text-text-muted">[{i + 1}]</span>
            {formatCitation(citation, format)}
          </li>
        ))}
      </ol>
    </Card>
  );
}
