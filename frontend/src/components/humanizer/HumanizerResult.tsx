import { Copy, RefreshCw } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Card } from '@/components/common/Card';
import { HumanScorePreview } from './HumanScorePreview';
import { useClipboard } from '@/hooks/useClipboard';
import type { HumanizeResult } from '@/api/humanizer';
import { cn } from '@/utils/helpers';

interface HumanizerResultProps {
  result: HumanizeResult;
  onRetry?: () => void;
  className?: string;
}

export function HumanizerResult({ result, onRetry, className }: HumanizerResultProps) {
  const { copyToClipboard } = useClipboard();

  return (
    <div className={cn('space-y-4', className)}>
      {/* Score summary */}
      <Card>
        <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-around">
          <HumanScorePreview score={result.human_score} />
          <div className="space-y-2 text-center sm:text-left">
            <div className="text-sm text-text-muted">
              Original AI Score: <span className="font-medium text-ai">{result.original_ai_score.toFixed(0)}%</span>
            </div>
            <div className="text-sm text-text-muted">
              New AI Score: <span className="font-medium text-human">{result.humanized_ai_score.toFixed(0)}%</span>
            </div>
            <div className="text-sm text-text-muted">
              Readability: <span className="font-medium text-text-primary">{result.readability_score.toFixed(0)}</span>
            </div>
            <div className="text-sm text-text-muted">
              Iterations: <span className="font-medium text-text-primary">{result.iterations_used}</span>
            </div>
          </div>
        </div>
      </Card>

      {/* Humanized text */}
      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-text-primary">Humanized Text</h3>
          <div className="flex gap-2">
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<Copy size={14} />}
              onClick={() => copyToClipboard(result.humanized_text)}
            >
              Copy
            </Button>
            {onRetry && (
              <Button
                variant="ghost"
                size="sm"
                leftIcon={<RefreshCw size={14} />}
                onClick={onRetry}
              >
                Retry
              </Button>
            )}
          </div>
        </div>
        <div className="rounded-lg bg-background p-4 text-sm leading-relaxed text-text-primary">
          {result.humanized_text}
        </div>
      </Card>
    </div>
  );
}
