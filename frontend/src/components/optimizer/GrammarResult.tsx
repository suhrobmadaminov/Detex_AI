import { AlertCircle, Check, Copy } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { useClipboard } from '@/hooks/useClipboard';
import type { GrammarResult as GrammarResultType } from '@/api/optimizer';
import { cn } from '@/utils/helpers';

interface GrammarResultProps {
  result: GrammarResultType;
  className?: string;
}

export function GrammarResult({ result, className }: GrammarResultProps) {
  const { copyToClipboard } = useClipboard();

  return (
    <div className={cn('space-y-4', className)}>
      {/* Summary */}
      <Card>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-text-primary">Grammar Check</h3>
            <Badge variant={result.error_count === 0 ? 'success' : 'warning'}>
              {result.error_count} {result.error_count === 1 ? 'error' : 'errors'} found
            </Badge>
          </div>
          <Button
            variant="ghost"
            size="sm"
            leftIcon={<Copy size={14} />}
            onClick={() => copyToClipboard(result.corrected_text)}
          >
            Copy Corrected
          </Button>
        </div>
      </Card>

      {/* Error list */}
      {result.errors.length > 0 && (
        <div className="space-y-2">
          {result.errors.map((error, i) => (
            <Card key={i} padding="sm">
              <div className="flex items-start gap-3">
                <AlertCircle size={16} className="mt-0.5 shrink-0 text-mixed" />
                <div className="min-w-0 flex-1">
                  <div className="mb-1 flex items-center gap-2">
                    <p className="text-sm font-medium text-text-primary">{error.message}</p>
                    <Badge variant="default">{error.category}</Badge>
                  </div>
                  <div className="mb-2 rounded bg-background p-2 font-mono text-xs">
                    <span className="text-text-muted">...</span>
                    <span className="bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400">
                      {error.context.slice(error.offset, error.offset + error.length)}
                    </span>
                    <span className="text-text-muted">...</span>
                  </div>
                  <div className="flex items-center gap-1 text-xs text-human">
                    <Check size={12} />
                    <span>Suggestion: {error.suggestion}</span>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Corrected text */}
      <Card>
        <h3 className="mb-2 text-sm font-semibold text-text-primary">Corrected Text</h3>
        <div className="rounded-lg bg-background p-4 text-sm leading-relaxed text-text-secondary">
          {result.corrected_text}
        </div>
      </Card>
    </div>
  );
}
