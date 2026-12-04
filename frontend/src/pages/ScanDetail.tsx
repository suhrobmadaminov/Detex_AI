import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  ArrowLeft,
  Download,
  Share2,
  ChevronDown,
  ChevronUp,
  Copy,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Spinner } from '@/components/common/Spinner';
import { cn, getScoreColor } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';
import { CLASSIFICATION_LABELS } from '@/utils/constants';

interface SentenceScore {
  text: string;
  index: number;
  score: number;
  label: string;
  word_scores?: Array<{ word: string; score: number }>;
}

interface LayerResult {
  name: string;
  score: number;
  weight: number;
  details: Record<string, unknown>;
}

interface ScanDetailData {
  id: string;
  text: string;
  ai_percentage: number;
  human_percentage: number;
  classification: string;
  confidence: string;
  sentence_scores: SentenceScore[];
  layer_results: LayerResult[];
  processing_time_ms: number;
  created_at: string;
  word_count: number;
  language: string;
}

export default function ScanDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [scan, setScan] = useState<ScanDetailData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [expandedLayers, setExpandedLayers] = useState<Set<string>>(new Set());
  const [hoveredSentence, setHoveredSentence] = useState<number | null>(null);
  const [showWordLevel, setShowWordLevel] = useState(false);

  useEffect(() => {
    const fetchScan = async () => {
      try {
        const response = await fetch(`/api/v1/detection/scans/${id}/result/`, {
          headers: {
            Authorization: `Bearer ${localStorage.getItem('detex_access_token')}`,
          },
        });
        if (response.ok) {
          const data = await response.json();
          setScan(data);
        }
      } catch {
        toast.error('Failed to load scan details.');
      } finally {
        setIsLoading(false);
      }
    };

    if (id) fetchScan();
  }, [id]);

  const toggleLayer = (name: string) => {
    setExpandedLayers((prev) => {
      const next = new Set(prev);
      if (next.has(name)) {
        next.delete(name);
      } else {
        next.add(name);
      }
      return next;
    });
  };

  const handleExportPDF = async () => {
    window.open(`/api/v1/detection/scans/${id}/export/pdf/`, '_blank');
  };

  const handleShare = async () => {
    const url = window.location.href;
    if (navigator.share) {
      await navigator.share({ title: 'Detex Scan Result', url });
    } else {
      navigator.clipboard.writeText(url);
    }
  };

  const handleCopyText = () => {
    if (scan) {
      navigator.clipboard.writeText(scan.text);
    }
  };

  if (isLoading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (!scan) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 text-center">
        <h2 className="text-xl font-bold text-text-primary">Scan Not Found</h2>
        <p className="mt-2 text-sm text-text-muted">This scan does not exist or you don't have access.</p>
        <Button className="mt-4" onClick={() => navigate('/dashboard')}>
          Go to Dashboard
        </Button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate(-1)}
            className="rounded-lg p-2 text-text-muted transition-colors hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="text-xl font-bold text-text-primary">Scan Result</h1>
            <p className="text-xs text-text-muted">
              {new Date(scan.created_at).toLocaleString()} | {scan.word_count} words | {scan.language.toUpperCase()} | {scan.processing_time_ms}ms
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" leftIcon={<Share2 size={14} />} onClick={handleShare}>
            Share
          </Button>
          <Button variant="outline" size="sm" leftIcon={<Download size={14} />} onClick={handleExportPDF}>
            Export PDF
          </Button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_0.6fr]">
        {/* Main Content */}
        <div className="space-y-6">
          {/* AI Score Gauge */}
          <div className="rounded-xl border border-border bg-surface p-6 text-center">
            <div
              className={cn(
                'mx-auto flex h-36 w-36 items-center justify-center rounded-full border-[10px]',
                scan.ai_percentage > 70
                  ? 'border-red-500'
                  : scan.ai_percentage > 40
                    ? 'border-yellow-500'
                    : 'border-green-500',
              )}
            >
              <div>
                <span className={cn('text-4xl font-bold', getScoreColor(scan.ai_percentage))}>
                  {formatPercentage(scan.ai_percentage, 0)}
                </span>
                <p className="text-xs text-text-muted">AI Probability</p>
              </div>
            </div>

            <div className="mt-4 flex items-center justify-center gap-3">
              <Badge variant={scan.classification as 'human' | 'ai' | 'mixed' | 'paraphrased'}>
                {CLASSIFICATION_LABELS[scan.classification] || scan.classification}
              </Badge>
              <Badge variant={scan.confidence === 'high' ? 'success' : scan.confidence === 'medium' ? 'warning' : 'default'}>
                {scan.confidence} confidence
              </Badge>
            </div>

            <div className="mx-auto mt-4 flex max-w-xs justify-between text-sm">
              <div>
                <span className="font-semibold text-green-600">{formatPercentage(scan.human_percentage, 0)}</span>
                <p className="text-xs text-text-muted">Human</p>
              </div>
              <div>
                <span className="font-semibold text-red-600">{formatPercentage(scan.ai_percentage, 0)}</span>
                <p className="text-xs text-text-muted">AI</p>
              </div>
            </div>
          </div>

          {/* Sentence Heatmap */}
          <div className="rounded-xl border border-border bg-surface p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-text-primary">Sentence Heatmap</h2>
              <button
                onClick={() => setShowWordLevel(!showWordLevel)}
                className="text-xs text-primary-600 hover:underline"
              >
                {showWordLevel ? 'Hide word-level' : 'Show word-level'}
              </button>
            </div>

            <div className="rounded-lg border border-border bg-background p-4 leading-relaxed">
              {scan.sentence_scores.map((sent) => (
                <span key={sent.index}>
                  {showWordLevel && sent.word_scores ? (
                    // Word-level highlights
                    sent.word_scores.map((ws, wi) => (
                      <span
                        key={wi}
                        className={cn(
                          'inline rounded-sm px-0.5',
                          ws.score > 0.7
                            ? 'bg-red-200 dark:bg-red-800/40'
                            : ws.score > 0.4
                              ? 'bg-yellow-200 dark:bg-yellow-800/40'
                              : 'bg-green-100 dark:bg-green-800/20',
                        )}
                        title={`AI: ${Math.round(ws.score * 100)}%`}
                      >
                        {ws.word}
                      </span>
                    ))
                  ) : (
                    // Sentence-level highlights
                    <span
                      className={cn(
                        'inline cursor-pointer rounded px-0.5 transition-all',
                        sent.score > 0.7
                          ? 'bg-red-200/60 dark:bg-red-800/30'
                          : sent.score > 0.4
                            ? 'bg-yellow-200/60 dark:bg-yellow-800/30'
                            : 'bg-green-100/60 dark:bg-green-800/20',
                        hoveredSentence === sent.index && 'ring-2 ring-primary-400',
                      )}
                      onMouseEnter={() => setHoveredSentence(sent.index)}
                      onMouseLeave={() => setHoveredSentence(null)}
                    >
                      {sent.text}
                    </span>
                  )}
                  {' '}

                  {/* Tooltip */}
                  {hoveredSentence === sent.index && !showWordLevel && (
                    <span className="inline-block rounded bg-gray-900 px-2 py-0.5 text-xs text-white dark:bg-gray-100 dark:text-gray-900">
                      AI: {Math.round(sent.score * 100)}% | {sent.label}
                    </span>
                  )}
                </span>
              ))}
            </div>

            {/* Legend */}
            <div className="mt-3 flex gap-4 text-xs text-text-muted">
              <span className="flex items-center gap-1">
                <span className="inline-block h-3 w-3 rounded bg-green-200 dark:bg-green-800/30" /> Human
              </span>
              <span className="flex items-center gap-1">
                <span className="inline-block h-3 w-3 rounded bg-yellow-200 dark:bg-yellow-800/30" /> Mixed
              </span>
              <span className="flex items-center gap-1">
                <span className="inline-block h-3 w-3 rounded bg-red-200 dark:bg-red-800/30" /> AI
              </span>
            </div>
          </div>

          {/* Original Text */}
          <div className="rounded-xl border border-border bg-surface p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-text-primary">Original Text</h2>
              <Button variant="ghost" size="sm" leftIcon={<Copy size={14} />} onClick={handleCopyText}>
                Copy
              </Button>
            </div>
            <div className="max-h-[200px] overflow-y-auto rounded-lg border border-border bg-background p-4 text-sm leading-relaxed text-text-primary">
              {scan.text}
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Layer Breakdown */}
          <div className="rounded-xl border border-border bg-surface p-6">
            <h2 className="mb-4 text-sm font-semibold text-text-primary">Layer Breakdown</h2>
            <div className="space-y-2">
              {scan.layer_results.map((layer) => (
                <div key={layer.name} className="rounded-lg border border-border bg-background">
                  <button
                    onClick={() => toggleLayer(layer.name)}
                    className="flex w-full items-center justify-between p-3 text-left"
                  >
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium text-text-primary">{layer.name}</span>
                        <span className={cn('text-sm font-bold', getScoreColor(layer.score * 100))}>
                          {formatPercentage(layer.score * 100, 0)}
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                        <div
                          className={cn(
                            'h-full rounded-full transition-all',
                            layer.score > 0.7
                              ? 'bg-red-500'
                              : layer.score > 0.4
                                ? 'bg-yellow-500'
                                : 'bg-green-500',
                          )}
                          style={{ width: `${layer.score * 100}%` }}
                        />
                      </div>
                      <p className="mt-1 text-xs text-text-muted">Weight: {(layer.weight * 100).toFixed(0)}%</p>
                    </div>
                    <span className="ml-2">
                      {expandedLayers.has(layer.name) ? (
                        <ChevronUp size={16} className="text-text-muted" />
                      ) : (
                        <ChevronDown size={16} className="text-text-muted" />
                      )}
                    </span>
                  </button>

                  {expandedLayers.has(layer.name) && (
                    <div className="border-t border-border px-3 pb-3 pt-2">
                      <pre className="max-h-[150px] overflow-auto rounded bg-gray-50 p-2 text-xs text-text-muted dark:bg-gray-800">
                        {JSON.stringify(layer.details, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Quick Stats */}
          <div className="rounded-xl border border-border bg-surface p-6">
            <h2 className="mb-4 text-sm font-semibold text-text-primary">Details</h2>
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Scan ID</span>
                <span className="font-mono text-xs text-text-primary">{scan.id.slice(0, 12)}...</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Word Count</span>
                <span className="text-text-primary">{scan.word_count}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Language</span>
                <span className="text-text-primary">{scan.language.toUpperCase()}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Processing Time</span>
                <span className="text-text-primary">{scan.processing_time_ms}ms</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Sentences</span>
                <span className="text-text-primary">{scan.sentence_scores.length}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-muted">Layers Used</span>
                <span className="text-text-primary">{scan.layer_results.length}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
