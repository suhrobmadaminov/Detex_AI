import { CheckCircle, XCircle, AlertTriangle, HelpCircle } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import type { Claim } from '@/api/plagiarism';
import { cn } from '@/utils/helpers';

interface FactCheckResultProps {
  claims: Claim[];
  overallAccuracy: number;
  className?: string;
}

const verdictConfig: Record<string, {
  icon: React.ElementType;
  variant: 'success' | 'error' | 'warning' | 'info';
  label: string;
}> = {
  verified: { icon: CheckCircle, variant: 'success', label: 'Verified' },
  false: { icon: XCircle, variant: 'error', label: 'False' },
  disputed: { icon: AlertTriangle, variant: 'warning', label: 'Disputed' },
  unverified: { icon: HelpCircle, variant: 'info', label: 'Unverified' },
};

export function FactCheckResult({ claims, overallAccuracy, className }: FactCheckResultProps) {
  return (
    <div className={cn('space-y-4', className)}>
      {/* Overall accuracy */}
      <Card>
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-text-primary">Fact Check Results</h3>
          <Badge variant={overallAccuracy > 70 ? 'success' : overallAccuracy > 40 ? 'warning' : 'error'}>
            {overallAccuracy.toFixed(0)}% Accuracy
          </Badge>
        </div>
        <p className="mt-1 text-xs text-text-muted">
          {claims.length} claims identified and verified
        </p>
      </Card>

      {/* Individual claims */}
      {claims.map((claim, i) => {
        const config = verdictConfig[claim.verdict] ?? verdictConfig.unverified!;
        const Icon = config.icon;

        return (
          <Card key={i} padding="sm">
            <div className="flex items-start gap-3">
              <Icon size={18} className={cn('mt-0.5 shrink-0', {
                'text-human': claim.verdict === 'verified',
                'text-ai': claim.verdict === 'false',
                'text-mixed': claim.verdict === 'disputed',
                'text-primary-500': claim.verdict === 'unverified',
              })} />
              <div className="min-w-0 flex-1">
                <div className="mb-1 flex items-center gap-2">
                  <p className="text-sm font-medium text-text-primary">{claim.text}</p>
                  <Badge variant={config.variant}>{config.label}</Badge>
                </div>
                <p className="mb-2 text-xs text-text-secondary">{claim.explanation}</p>
                {claim.sources.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {claim.sources.map((src, j) => (
                      <a
                        key={j}
                        href={src}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs text-primary-600 hover:underline"
                      >
                        Source {j + 1}
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </Card>
        );
      })}
    </div>
  );
}
