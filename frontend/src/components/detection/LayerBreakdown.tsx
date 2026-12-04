import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { cn } from '@/utils/helpers';
import { ProgressBar } from '@/components/common/ProgressBar';


interface LayerBreakdownProps {
  layers: Record<string, { score: number; [key: string]: unknown }>;
  className?: string;
}

const LAYER_CONFIG: Array<{ key: string; label: string; weight: number }> = [
  { key: 'statistical', label: 'Layer 1: Statistical Analysis', weight: 15 },
  { key: 'binoculars', label: 'Layer 2: Zero-Shot (Binoculars)', weight: 25 },
  { key: 'classifier', label: 'Layer 3: Deep Learning Classifier', weight: 35 },
  { key: 'paraphrase', label: 'Layer 4: Paraphrase Detector', weight: 20 },
  { key: 'internet_search', label: 'Layer 5: Internet Search', weight: 5 },
];

export function LayerBreakdown({ layers, className }: LayerBreakdownProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className={cn('rounded-lg border border-border', className)}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between px-4 py-3 text-sm font-medium text-text-primary hover:bg-gray-50"
      >
        Layer Breakdown
        {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>

      {expanded && (
        <div className="space-y-3 border-t border-border px-4 py-3">
          {LAYER_CONFIG.map((config) => {
            const layer = layers[config.key];
            const score = layer ? (typeof layer.score === 'number' ? layer.score : 0) : 0;
            const isActive = layer && layer.status !== 'not_active';

            return (
              <div key={config.key}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className={cn('font-medium', isActive ? 'text-text-primary' : 'text-text-muted')}>
                    {config.label}
                  </span>
                  <span className="text-text-muted">
                    {isActive ? `${(score * 100).toFixed(0)}%` : 'Inactive'} · {config.weight}% weight
                  </span>
                </div>
                <ProgressBar
                  value={isActive ? score * 100 : 0}
                  max={100}
                  color={score > 0.7 ? 'ai' : score > 0.4 ? 'mixed' : 'human'}
                  size="sm"
                />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
