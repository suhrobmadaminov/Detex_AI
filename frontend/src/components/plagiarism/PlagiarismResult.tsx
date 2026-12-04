import { Card } from '@/components/common/Card';
import { AIScoreGauge } from '@/components/detection/AIScoreGauge';
import { SourceMatch } from './SourceMatch';
import type { PlagiarismResult as PlagiarismResultType } from '@/api/plagiarism';
import { cn } from '@/utils/helpers';

interface PlagiarismResultProps {
  result: PlagiarismResultType;
  className?: string;
}

export function PlagiarismResult({ result, className }: PlagiarismResultProps) {
  return (
    <div className={cn('space-y-4', className)}>
      {/* Overall similarity */}
      <Card>
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-around">
          <AIScoreGauge
            score={result.overall_similarity}
            size="lg"
            label="Similarity Score"
          />
          <div className="space-y-2 text-center sm:text-left">
            <p className="text-sm text-text-muted">
              Sources found: <span className="font-medium text-text-primary">{result.sources.length}</span>
            </p>
            <p className="text-sm text-text-muted">
              Words analyzed: <span className="font-medium text-text-primary">{result.word_count.toLocaleString()}</span>
            </p>
            {result.processing_time_ms && (
              <p className="text-sm text-text-muted">
                Processing time: <span className="font-medium text-text-primary">{(result.processing_time_ms / 1000).toFixed(1)}s</span>
              </p>
            )}
          </div>
        </div>
      </Card>

      {/* Source matches */}
      {result.sources.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-text-primary">
            Matched Sources ({result.sources.length})
          </h3>
          {result.sources.map((source, i) => (
            <SourceMatch key={i} source={source} />
          ))}
        </div>
      )}

      {result.sources.length === 0 && (
        <Card>
          <div className="py-8 text-center">
            <p className="text-sm font-medium text-human">No plagiarism detected</p>
            <p className="mt-1 text-xs text-text-muted">The text appears to be original content.</p>
          </div>
        </Card>
      )}
    </div>
  );
}
