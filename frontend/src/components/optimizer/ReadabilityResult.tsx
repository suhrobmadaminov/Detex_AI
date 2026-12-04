import { Card } from '@/components/common/Card';
import { ProgressBar } from '@/components/common/ProgressBar';
import { Badge } from '@/components/common/Badge';
import type { ReadabilityScores } from '@/api/optimizer';
import { cn } from '@/utils/helpers';

interface ReadabilityResultProps {
  scores: ReadabilityScores;
  className?: string;
}

interface ScoreItem {
  label: string;
  value: number;
  max: number;
  description: string;
}

export function ReadabilityResult({ scores, className }: ReadabilityResultProps) {
  const scoreItems: ScoreItem[] = [
    {
      label: 'Flesch Reading Ease',
      value: Math.max(0, scores.flesch_reading_ease),
      max: 100,
      description: 'Higher = easier to read',
    },
    {
      label: 'Flesch-Kincaid Grade',
      value: scores.flesch_kincaid_grade,
      max: 20,
      description: 'US grade level needed',
    },
    {
      label: 'Gunning Fog Index',
      value: scores.gunning_fog,
      max: 20,
      description: 'Years of education needed',
    },
    {
      label: 'Coleman-Liau Index',
      value: scores.coleman_liau,
      max: 20,
      description: 'US grade level',
    },
    {
      label: 'SMOG Index',
      value: scores.smog_index,
      max: 20,
      description: 'Years of education needed',
    },
    {
      label: 'Automated Readability Index',
      value: scores.ari,
      max: 20,
      description: 'US grade level',
    },
  ];

  return (
    <Card className={cn(className)}>
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-text-primary">Readability Analysis</h3>
        <Badge variant="info">{scores.grade_level}</Badge>
      </div>

      <div className="mb-4 text-xs text-text-muted">
        Estimated reading time: {scores.reading_time_minutes.toFixed(1)} minutes
      </div>

      <div className="space-y-4">
        {scoreItems.map((item) => (
          <div key={item.label}>
            <div className="mb-1 flex items-center justify-between text-xs">
              <span className="font-medium text-text-primary">{item.label}</span>
              <span className="text-text-muted">
                {item.value.toFixed(1)} / {item.max}
              </span>
            </div>
            <ProgressBar
              value={item.value}
              max={item.max}
              color={item.value / item.max > 0.7 ? 'human' : item.value / item.max > 0.4 ? 'mixed' : 'ai'}
              size="sm"
            />
            <p className="mt-0.5 text-xs text-text-muted">{item.description}</p>
          </div>
        ))}
      </div>
    </Card>
  );
}
