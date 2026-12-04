import { useState } from 'react';
import { cn } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';

interface SentenceScore {
  text: string;
  index: number;
  score: number;
  label: string;
}

interface SentenceHeatmapProps {
  sentences: SentenceScore[];
  className?: string;
}

function getSentenceBg(score: number): string {
  if (score <= 0.3) return 'bg-human-light/60 hover:bg-human-light';
  if (score <= 0.5) return 'bg-mixed-light/60 hover:bg-mixed-light';
  if (score <= 0.7) return 'bg-orange-100/60 hover:bg-orange-100';
  return 'bg-ai-light/60 hover:bg-ai-light';
}

export function SentenceHeatmap({ sentences, className }: SentenceHeatmapProps) {
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);

  return (
    <div className={cn('rounded-lg border border-border p-4', className)}>
      <div className="leading-relaxed">
        {sentences.map((sent) => (
          <span
            key={sent.index}
            className={cn(
              'relative inline cursor-pointer rounded px-0.5 py-0.5 transition-colors',
              getSentenceBg(sent.score),
            )}
            onMouseEnter={() => setHoveredIndex(sent.index)}
            onMouseLeave={() => setHoveredIndex(null)}
          >
            {sent.text}{' '}

            {/* Tooltip */}
            {hoveredIndex === sent.index && (
              <span className="absolute -top-10 left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded-lg bg-navy px-3 py-1.5 text-xs text-white shadow-lg">
                AI: {formatPercentage(sent.score * 100)} · {sent.label}
              </span>
            )}
          </span>
        ))}
      </div>

      {/* Legend */}
      <div className="mt-4 flex items-center gap-4 text-xs text-text-muted">
        <span className="flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-human-light" /> Human
        </span>
        <span className="flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-mixed-light" /> Mixed
        </span>
        <span className="flex items-center gap-1">
          <span className="h-3 w-3 rounded-sm bg-ai-light" /> AI
        </span>
      </div>
    </div>
  );
}
