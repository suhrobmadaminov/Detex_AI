import { useState } from 'react';
import { cn } from '@/utils/helpers';
import type { WordHighlight as WordHighlightType } from '@/api/types';

interface WordHighlightProps {
  text: string;
  highlights: WordHighlightType[];
  className?: string;
}

export function WordHighlight({ text, highlights, className }: WordHighlightProps) {
  const [hoveredWord, setHoveredWord] = useState<WordHighlightType | null>(null);

  const highlightMap = new Map<string, WordHighlightType>();
  highlights.forEach((h) => {
    highlightMap.set(h.word.toLowerCase(), h);
  });

  const words = text.split(/(\s+)/);

  return (
    <div className={cn('rounded-lg border border-border p-4 leading-relaxed', className)}>
      {words.map((word, i) => {
        const highlight = highlightMap.get(word.toLowerCase().replace(/[^a-zA-Z0-9]/g, ''));
        if (!highlight) {
          return <span key={i}>{word}</span>;
        }

        const intensity = highlight.ai_probability;
        const underlineColor =
          intensity > 0.7 ? 'decoration-ai' : intensity > 0.4 ? 'decoration-mixed' : 'decoration-paraphrased';

        return (
          <span
            key={i}
            className={cn(
              'relative cursor-pointer underline decoration-2 underline-offset-4',
              underlineColor,
            )}
            onMouseEnter={() => setHoveredWord(highlight)}
            onMouseLeave={() => setHoveredWord(null)}
          >
            {word}
            {hoveredWord === highlight && (
              <span className="absolute -top-12 left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded-lg bg-navy px-3 py-2 text-xs text-white shadow-lg">
                <span className="font-medium">{(intensity * 100).toFixed(0)}% AI</span>
                <span className="ml-2 text-gray-300">{highlight.reason}</span>
              </span>
            )}
          </span>
        );
      })}
    </div>
  );
}
