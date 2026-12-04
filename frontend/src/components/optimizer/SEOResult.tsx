import { Card } from '@/components/common/Card';
import { AIScoreGauge } from '@/components/detection/AIScoreGauge';
import { ProgressBar } from '@/components/common/ProgressBar';
import { Badge } from '@/components/common/Badge';
import type { SEOResult as SEOResultType } from '@/api/optimizer';
import { cn } from '@/utils/helpers';

interface SEOResultProps {
  result: SEOResultType;
  className?: string;
}

export function SEOResult({ result, className }: SEOResultProps) {
  const topKeywords = Object.entries(result.keyword_density)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 10);

  return (
    <div className={cn('space-y-4', className)}>
      {/* Overall score */}
      <Card>
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-around">
          <AIScoreGauge
            score={result.score}
            size="md"
            label="SEO Score"
          />
          <div className="space-y-2 text-center sm:text-left">
            <p className="text-sm text-text-muted">
              Word count: <span className="font-medium text-text-primary">{result.word_count.toLocaleString()}</span>
            </p>
            <p className="text-sm text-text-muted">
              Meta quality: <span className="font-medium text-text-primary">{result.meta_description_quality.toFixed(0)}%</span>
            </p>
          </div>
        </div>
      </Card>

      {/* Keyword density */}
      <Card>
        <h3 className="mb-3 text-sm font-semibold text-text-primary">Keyword Density</h3>
        <div className="space-y-2">
          {topKeywords.map(([keyword, density]) => (
            <div key={keyword} className="flex items-center gap-3">
              <span className="w-28 truncate text-xs font-medium text-text-primary">{keyword}</span>
              <div className="flex-1">
                <ProgressBar
                  value={density}
                  max={5}
                  color={density > 3 ? 'ai' : density > 1.5 ? 'mixed' : 'human'}
                  size="sm"
                />
              </div>
              <span className="w-12 text-right text-xs text-text-muted">{density.toFixed(1)}%</span>
            </div>
          ))}
        </div>
      </Card>

      {/* Heading structure */}
      {result.heading_structure.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-text-primary">Heading Structure</h3>
          <div className="space-y-1">
            {result.heading_structure.map((heading, i) => (
              <div key={i} className="flex items-center gap-2">
                <Badge variant="default">{heading.tag.toUpperCase()}</Badge>
                <span className="text-sm text-text-secondary">{heading.text}</span>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Suggestions */}
      {result.suggestions.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold text-text-primary">Suggestions</h3>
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
