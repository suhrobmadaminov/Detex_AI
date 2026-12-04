import { Card } from '@/components/common/Card';
import { AIScoreGauge } from '@/components/detection/AIScoreGauge';
import { ProgressBar } from '@/components/common/ProgressBar';
import type { GEOResult as GEOResultType } from '@/api/optimizer';
import { cn } from '@/utils/helpers';

interface GEOResultProps {
  result: GEOResultType;
  className?: string;
}

interface MetricItem {
  label: string;
  value: number;
  description: string;
}

export function GEOResult({ result, className }: GEOResultProps) {
  const metrics: MetricItem[] = [
    {
      label: 'Structured Data',
      value: result.structured_data_score,
      description: 'How well content uses structured data markup',
    },
    {
      label: 'FAQ Readiness',
      value: result.faq_readiness,
      description: 'Suitability for FAQ-based search features',
    },
    {
      label: 'Citation Score',
      value: result.citation_score,
      description: 'Quality and presence of citations and references',
    },
    {
      label: 'Entity Coverage',
      value: result.entity_coverage,
      description: 'Coverage of relevant entities and topics',
    },
  ];

  return (
    <div className={cn('space-y-4', className)}>
      {/* Overall score */}
      <Card>
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-around">
          <AIScoreGauge
            score={result.score}
            size="md"
            label="GEO Score"
          />
          <div className="space-y-3">
            {metrics.map((metric) => (
              <div key={metric.label}>
                <div className="mb-0.5 flex items-center justify-between text-xs">
                  <span className="font-medium text-text-primary">{metric.label}</span>
                  <span className="text-text-muted">{metric.value.toFixed(0)}%</span>
                </div>
                <ProgressBar
                  value={metric.value}
                  max={100}
                  color={metric.value > 70 ? 'human' : metric.value > 40 ? 'mixed' : 'ai'}
                  size="sm"
                />
              </div>
            ))}
          </div>
        </div>
      </Card>

      {/* Suggestions */}
      {result.suggestions.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-text-primary">GEO Optimization Tips</h3>
          <ul className="space-y-2">
            {result.suggestions.map((suggestion, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-text-secondary">
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-primary-500" />
                {suggestion}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
