import { useMemo } from 'react';
import { cn } from '@/utils/helpers';
import { Card } from '@/components/common/Card';

interface DiffViewProps {
  original: string;
  modified: string;
  className?: string;
}

interface DiffSegment {
  type: 'same' | 'added' | 'removed';
  text: string;
}

function computeWordDiff(original: string, modified: string): DiffSegment[] {
  const origWords = original.split(/(\s+)/);
  const modWords = modified.split(/(\s+)/);
  const segments: DiffSegment[] = [];

  let i = 0;
  let j = 0;

  while (i < origWords.length && j < modWords.length) {
    if (origWords[i] === modWords[j]) {
      segments.push({ type: 'same', text: origWords[i]! });
      i++;
      j++;
    } else {
      // Look ahead for match
      let foundInMod = -1;
      for (let k = j + 1; k < Math.min(j + 5, modWords.length); k++) {
        if (origWords[i] === modWords[k]) {
          foundInMod = k;
          break;
        }
      }

      if (foundInMod >= 0) {
        // Words in modified before match are additions
        for (let k = j; k < foundInMod; k++) {
          segments.push({ type: 'added', text: modWords[k]! });
        }
        j = foundInMod;
      } else {
        segments.push({ type: 'removed', text: origWords[i]! });
        segments.push({ type: 'added', text: modWords[j]! });
        i++;
        j++;
      }
    }
  }

  while (i < origWords.length) {
    segments.push({ type: 'removed', text: origWords[i]! });
    i++;
  }
  while (j < modWords.length) {
    segments.push({ type: 'added', text: modWords[j]! });
    j++;
  }

  return segments;
}

export function DiffView({ original, modified, className }: DiffViewProps) {
  const segments = useMemo(() => computeWordDiff(original, modified), [original, modified]);

  return (
    <Card className={cn(className)}>
      <h3 className="mb-3 text-sm font-semibold text-text-primary">Changes</h3>
      <div className="rounded-lg bg-background p-4 font-mono text-sm leading-relaxed">
        {segments.map((seg, i) => {
          if (seg.type === 'same') {
            return <span key={i}>{seg.text}</span>;
          }
          if (seg.type === 'removed') {
            return (
              <span key={i} className="bg-red-100 text-red-700 line-through dark:bg-red-900/30 dark:text-red-400">
                {seg.text}
              </span>
            );
          }
          return (
            <span key={i} className="bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
              {seg.text}
            </span>
          );
        })}
      </div>
    </Card>
  );
}
