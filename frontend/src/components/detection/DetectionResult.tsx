import { AIScoreGauge } from './AIScoreGauge';
import { ClassificationBadge } from './ClassificationBadge';
import { ConfidenceBadge } from './ConfidenceBadge';
import { SentenceHeatmap } from './SentenceHeatmap';
import { LayerBreakdown } from './LayerBreakdown';
import { QuickActions } from './QuickActions';
import { Card } from '@/components/common/Card';
import type { ScanResult } from '@/api/types';
import { cn } from '@/utils/helpers';

interface DetectionResultProps {
  result: ScanResult;
  onHumanize?: () => void;
  onDownload?: () => void;
  onShare?: () => void;
  onNewScan?: () => void;
  className?: string;
}

export function DetectionResult({
  result,
  onHumanize,
  onDownload,
  onShare,
  onNewScan,
  className,
}: DetectionResultProps) {
  const layerMap: Record<string, { score: number; status: string }> = {};
  result.layer_details.forEach((layer) => {
    layerMap[layer.name] = { score: layer.score, status: 'active' };
  });

  return (
    <div className={cn('space-y-6', className)}>
      {/* Top scores */}
      <Card>
        <div className="flex flex-col items-center gap-6 sm:flex-row sm:justify-around">
          <AIScoreGauge score={result.ai_percentage} size="lg" label="AI Probability" />
          <div className="flex flex-col items-center gap-3">
            <ClassificationBadge classification={result.classification} />
            <ConfidenceBadge confidence={result.confidence} />
          </div>
          <AIScoreGauge score={result.human_percentage} size="lg" label="Human Probability" />
        </div>
      </Card>

      {/* Sentence heatmap */}
      {result.sentence_scores.length > 0 && (
        <Card padding="none">
          <div className="border-b border-border px-6 py-3">
            <h3 className="text-sm font-semibold text-text-primary">Sentence Analysis</h3>
          </div>
          <div className="p-4">
            <SentenceHeatmap sentences={result.sentence_scores} />
          </div>
        </Card>
      )}

      {/* Layer breakdown */}
      <LayerBreakdown layers={layerMap} />

      {/* Quick actions */}
      <QuickActions
        onHumanize={onHumanize}
        onDownload={onDownload}
        onShare={onShare}
        onNewScan={onNewScan}
      />
    </div>
  );
}
