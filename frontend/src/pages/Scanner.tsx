import { useState, useRef, useCallback, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import toast from 'react-hot-toast';
import { ScanSearch, Upload, Globe, AlertCircle, Sparkles } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Spinner } from '@/components/common/Spinner';
import { cn, getScoreColor } from '@/utils/helpers';
import { formatPercentage, formatNumber } from '@/utils/formatters';
import { MIN_WORDS_FOR_SCAN, CLASSIFICATION_LABELS } from '@/utils/constants';

type Tab = 'text' | 'file' | 'url';

interface ScanResultData {
  ai_percentage: number;
  human_percentage: number;
  classification: string;
  confidence: string;
  sentence_scores: Array<{
    text: string;
    index: number;
    score: number;
    label: string;
  }>;
  processing_time_ms: number;
}

export default function Scanner() {
  const { t } = useTranslation();
  const [activeTab, setActiveTab] = useState<Tab>('text');
  const [text, setText] = useState('');
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<ScanResultData | null>(null);

  const pollTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Clean up polling timeout on unmount
  useEffect(() => {
    return () => {
      if (pollTimeoutRef.current) {
        clearTimeout(pollTimeoutRef.current);
        pollTimeoutRef.current = null;
      }
    };
  }, []);

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const charCount = text.length;
  const canScan = wordCount >= MIN_WORDS_FOR_SCAN;

  const handleScan = useCallback(async () => {
    if (!canScan) return;

    // Clear any existing polling timeout
    if (pollTimeoutRef.current) {
      clearTimeout(pollTimeoutRef.current);
      pollTimeoutRef.current = null;
    }

    setIsScanning(true);
    setResult(null);

    try {
      const response = await fetch('/api/v1/detection/text/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, language: 'auto' }),
      });

      if (response.ok) {
        const scan = await response.json();
        // Poll for result
        const pollResult = async () => {
          const res = await fetch(`/api/v1/detection/scans/${scan.id}/result/`);
          const data = await res.json();
          if (data.status === 'completed' || data.ai_percentage !== undefined) {
            setResult(data);
            setIsScanning(false);
            pollTimeoutRef.current = null;
          } else {
            pollTimeoutRef.current = setTimeout(pollResult, 1000);
          }
        };
        pollTimeoutRef.current = setTimeout(pollResult, 1500);
      }
    } catch {
      toast.error('Scan failed. Please try again.');
      setIsScanning(false);
    }
  }, [canScan, text]);

  const tabs: Array<{ key: Tab; label: string; icon: typeof ScanSearch }> = [
    { key: 'text', label: t('scanner.textTab'), icon: ScanSearch },
    { key: 'file', label: t('scanner.fileTab'), icon: Upload },
    { key: 'url', label: t('scanner.urlTab'), icon: Globe },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="mb-8 text-2xl font-bold text-text-primary">
        {t('scanner.title')}
      </h1>

      <div className="grid gap-8 lg:grid-cols-[1fr_0.8fr]">
        {/* Left Panel — Input */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-6">
          {/* Tabs */}
          <div className="mb-6 flex gap-1 rounded-lg bg-[var(--color-border-light,#F1F5F9)] p-1">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={cn(
                  'flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-sm font-medium transition-all',
                  activeTab === tab.key
                    ? 'bg-[var(--color-surface)] text-[var(--color-text-primary)] shadow-sm'
                    : 'text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)]',
                )}
              >
                <tab.icon size={16} />
                {tab.label}
              </button>
            ))}
          </div>

          {/* Text Input */}
          {activeTab === 'text' && (
            <div>
              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={t('scanner.placeholder')}
                className="min-h-[300px] w-full resize-none rounded-lg border border-[var(--color-border)] bg-[var(--color-background)] p-4 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
                disabled={isScanning}
              />

              {/* Word count and warnings */}
              <div className="mt-3 flex items-center justify-between">
                <div className="flex items-center gap-3 text-xs text-text-muted">
                  <span>{formatNumber(wordCount)} {t('scanner.words')}</span>
                  <span>{formatNumber(charCount)} {t('scanner.characters')}</span>
                </div>

                {wordCount > 0 && wordCount < MIN_WORDS_FOR_SCAN && (
                  <div className="flex items-center gap-1 text-xs text-orange-600">
                    <AlertCircle size={14} />
                    {t('scanner.minWarning')}
                  </div>
                )}
              </div>

              {/* Scan Button */}
              <Button
                className="mt-4"
                size="lg"
                fullWidth
                disabled={!canScan}
                isLoading={isScanning}
                onClick={handleScan}
                leftIcon={<ScanSearch size={18} />}
              >
                {isScanning ? t('scanner.scanning') : t('scanner.scanButton')}
              </Button>
            </div>
          )}

          {/* File Upload tab */}
          {activeTab === 'file' && (
            <div className="flex min-h-[300px] flex-col items-center justify-center rounded-lg border-2 border-dashed border-[var(--color-border)] p-8 text-center">
              <Upload size={40} className="mb-4 text-[var(--color-text-muted)]" />
              <p className="text-sm font-medium text-text-primary">
                Drop your file here, or browse
              </p>
              <p className="mt-1 text-xs text-text-muted">
                PDF, DOC, DOCX, TXT — up to 50MB
              </p>
              <Button variant="outline" size="sm" className="mt-4">
                Browse Files
              </Button>
            </div>
          )}

          {/* URL tab */}
          {activeTab === 'url' && (
            <div className="space-y-4">
              <input
                type="url"
                placeholder="https://example.com/article"
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-background)] px-4 py-3 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:border-primary-500 focus:outline-none"
              />
              <Button size="lg" fullWidth leftIcon={<Globe size={18} />}>
                Fetch & Scan
              </Button>
            </div>
          )}
        </div>

        {/* Right Panel — Results */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-6">
          {!result && !isScanning && (
            <div className="flex min-h-[400px] flex-col items-center justify-center text-center">
              <ScanSearch size={48} className="mb-4 text-[var(--color-text-muted)]" />
              <h3 className="text-lg font-semibold text-[var(--color-text-primary)]">
                {t('scanner.awaitingTitle')}
              </h3>
              <p className="mt-2 max-w-sm text-sm text-text-muted">
                {t('scanner.awaitingDesc')}
              </p>
            </div>
          )}

          {isScanning && (
            <div className="flex min-h-[400px] flex-col items-center justify-center">
              <Spinner size="lg" />
              <p className="mt-4 text-sm font-medium text-text-primary">
                {t('scanner.scanning')}
              </p>
              <div className="mt-6 w-full max-w-xs space-y-2">
                {['Statistical analysis', 'Deep learning classifier', 'Computing final score'].map(
                  (step, _i) => (
                    <div key={step} className="flex items-center gap-2 text-xs text-text-muted">
                      <Spinner size="sm" />
                      {step}...
                    </div>
                  ),
                )}
              </div>
            </div>
          )}

          {result && (
            <div className="space-y-6">
              {/* Score Gauge */}
              <div className="text-center">
                <div
                  className={cn(
                    'mx-auto flex h-32 w-32 items-center justify-center rounded-full border-8',
                    result.ai_percentage > 70
                      ? 'border-ai'
                      : result.ai_percentage > 40
                        ? 'border-mixed'
                        : 'border-human',
                  )}
                >
                  <span className={cn('text-3xl font-bold', getScoreColor(result.ai_percentage))}>
                    {formatPercentage(result.ai_percentage, 0)}
                  </span>
                </div>
                <p className="mt-2 text-sm text-text-muted">{t('scanner.aiProbability')}</p>
              </div>

              {/* Classification */}
              <div className="flex items-center justify-center gap-3">
                <Badge
                  variant={result.classification as 'human' | 'ai' | 'mixed' | 'paraphrased'}
                >
                  {CLASSIFICATION_LABELS[result.classification] || result.classification}
                </Badge>
                <Badge variant={result.confidence === 'high' ? 'success' : result.confidence === 'medium' ? 'warning' : 'default'}>
                  {result.confidence} confidence
                </Badge>
              </div>

              {/* Sentence Heatmap */}
              {result.sentence_scores && result.sentence_scores.length > 0 && (
                <div>
                  <h3 className="mb-3 text-sm font-semibold text-text-primary">
                    {t('scanner.sentenceAnalysis')}
                  </h3>
                  <div className="max-h-[300px] space-y-1 overflow-y-auto rounded-lg border border-border p-3">
                    {result.sentence_scores.map((sent) => (
                      <span
                        key={sent.index}
                        className={cn(
                          'inline rounded px-0.5',
                          sent.score > 0.7
                            ? 'bg-ai-light'
                            : sent.score > 0.4
                              ? 'bg-mixed-light'
                              : 'bg-human-light',
                        )}
                        title={`AI: ${formatPercentage(sent.score * 100)}`}
                      >
                        {sent.text}{' '}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Actions */}
              <div className="flex flex-wrap gap-2">
                <Button size="sm" leftIcon={<Sparkles size={14} />}>
                  {t('scanner.humanize')}
                </Button>
                <Button variant="outline" size="sm">
                  {t('scanner.downloadPdf')}
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => { setResult(null); setText(''); }}
                >
                  {t('scanner.newScan')}
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
