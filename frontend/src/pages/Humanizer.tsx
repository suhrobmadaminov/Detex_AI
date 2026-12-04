import { useState, useRef, useCallback, useEffect } from 'react';
import toast from 'react-hot-toast';
import { Sparkles, Copy, Download, RotateCcw, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Spinner } from '@/components/common/Spinner';
import { cn, getScoreColor } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';

type Intensity = 'light' | 'balanced' | 'deep';
type Purpose = 'general' | 'academic' | 'business' | 'creative' | 'technical';
type Readability = 'simple' | 'moderate' | 'advanced';

interface HumanizerResult {
  humanized_text: string;
  original_ai_score: number;
  new_ai_score: number;
  changes_count: number;
}

export default function Humanizer() {
  const [inputText, setInputText] = useState('');
  const [intensity, setIntensity] = useState<Intensity>('balanced');
  const [purpose, setPurpose] = useState<Purpose>('general');
  const [readability, setReadability] = useState<Readability>('moderate');
  const [language, setLanguage] = useState('en');
  const [styleFingerprint, setStyleFingerprint] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<HumanizerResult | null>(null);
  const [showSettings, setShowSettings] = useState(true);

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

  const wordCount = inputText.trim() ? inputText.trim().split(/\s+/).length : 0;
  const canHumanize = wordCount >= 20;

  const handleHumanize = useCallback(async () => {
    if (!canHumanize) return;

    // Clear any existing polling timeout
    if (pollTimeoutRef.current) {
      clearTimeout(pollTimeoutRef.current);
      pollTimeoutRef.current = null;
    }

    setIsProcessing(true);
    setResult(null);

    try {
      const response = await fetch('/api/v1/humanizer/humanize/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: inputText,
          intensity,
          purpose,
          readability,
          language,
          style_fingerprint: styleFingerprint,
        }),
      });

      if (response.ok) {
        const task = await response.json();
        const pollResult = async () => {
          const res = await fetch(`/api/v1/humanizer/tasks/${task.id}/result/`);
          const data = await res.json();
          if (data.status === 'completed' || data.humanized_text) {
            setResult(data);
            setIsProcessing(false);
            pollTimeoutRef.current = null;
          } else {
            pollTimeoutRef.current = setTimeout(pollResult, 1500);
          }
        };
        pollTimeoutRef.current = setTimeout(pollResult, 2000);
      }
    } catch {
      toast.error('Humanization failed. Please try again.');
      setIsProcessing(false);
    }
  }, [canHumanize, inputText, intensity, purpose, readability, language, styleFingerprint]);

  const handleCopy = () => {
    if (result) {
      navigator.clipboard.writeText(result.humanized_text);
    }
  };

  const handleDownload = () => {
    if (!result) return;
    const blob = new Blob([result.humanized_text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'humanized-text.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleReset = () => {
    setInputText('');
    setResult(null);
  };

  // Compute simple diff highlights between original and humanized text
  const renderDiffView = () => {
    if (!result) return null;
    const originalWords = inputText.split(/\s+/);
    const humanizedWords = result.humanized_text.split(/\s+/);

    return (
      <div className="space-y-4">
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-muted">Original</h4>
          <div className="rounded-lg border border-border bg-red-50/50 p-4 text-sm leading-relaxed dark:bg-red-900/10">
            {originalWords.map((word, i) => {
              const changed = humanizedWords[i] !== word;
              return (
                <span key={i} className={changed ? 'bg-red-200 dark:bg-red-800/40' : ''}>
                  {word}{' '}
                </span>
              );
            })}
          </div>
        </div>
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-muted">Humanized</h4>
          <div className="rounded-lg border border-border bg-green-50/50 p-4 text-sm leading-relaxed dark:bg-green-900/10">
            {humanizedWords.map((word, i) => {
              const changed = originalWords[i] !== word;
              return (
                <span key={i} className={changed ? 'bg-green-200 dark:bg-green-800/40' : ''}>
                  {word}{' '}
                </span>
              );
            })}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">AI Humanizer</h1>
        <p className="mt-1 text-sm text-text-muted">
          Transform AI-generated text to bypass detection while preserving meaning.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left Panel - Input */}
        <div className="space-y-4">
          <div className="rounded-xl border border-border bg-surface p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-text-primary">Input Text</h2>
              <span className="text-xs text-text-muted">{wordCount} words</span>
            </div>

            <textarea
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Paste AI-generated text here (minimum 20 words)..."
              className="min-h-[250px] w-full resize-none rounded-lg border border-border bg-background p-4 text-sm text-text-primary placeholder:text-text-muted focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
              disabled={isProcessing}
            />

            {wordCount > 0 && wordCount < 20 && (
              <p className="mt-2 text-xs text-orange-600">Need at least 20 words to humanize.</p>
            )}
          </div>

          {/* Settings Panel */}
          <div className="rounded-xl border border-border bg-surface">
            <button
              onClick={() => setShowSettings(!showSettings)}
              className="flex w-full items-center justify-between p-4 text-sm font-semibold text-text-primary"
            >
              Settings
              {showSettings ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </button>

            {showSettings && (
              <div className="space-y-5 border-t border-border px-6 pb-6 pt-4">
                {/* Intensity Radio */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-text-muted">Intensity</label>
                  <div className="flex gap-2">
                    {(['light', 'balanced', 'deep'] as Intensity[]).map((val) => (
                      <button
                        key={val}
                        onClick={() => setIntensity(val)}
                        className={cn(
                          'flex-1 rounded-lg border px-3 py-2 text-sm font-medium capitalize transition-colors',
                          intensity === val
                            ? 'border-primary-500 bg-primary-50 text-primary-700'
                            : 'border-[var(--color-border)] text-[var(--color-text-muted)] hover:bg-[var(--color-hover)]',
                        )}
                      >
                        {val}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Purpose Selector */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-text-muted">Purpose</label>
                  <select
                    value={purpose}
                    onChange={(e) => setPurpose(e.target.value as Purpose)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-text-primary focus:border-primary-500 focus:outline-none"
                  >
                    <option value="general">General</option>
                    <option value="academic">Academic</option>
                    <option value="business">Business</option>
                    <option value="creative">Creative Writing</option>
                    <option value="technical">Technical</option>
                  </select>
                </div>

                {/* Readability Selector */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-text-muted">Readability</label>
                  <select
                    value={readability}
                    onChange={(e) => setReadability(e.target.value as Readability)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-text-primary focus:border-primary-500 focus:outline-none"
                  >
                    <option value="simple">Simple</option>
                    <option value="moderate">Moderate</option>
                    <option value="advanced">Advanced</option>
                  </select>
                </div>

                {/* Language Select */}
                <div>
                  <label className="mb-2 block text-xs font-medium text-text-muted">Language</label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-text-primary focus:border-primary-500 focus:outline-none"
                  >
                    <option value="en">English</option>
                    <option value="ru">Russian</option>
                    <option value="uz">Uzbek</option>
                    <option value="auto">Auto-detect</option>
                  </select>
                </div>

                {/* Style Fingerprint Toggle */}
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-sm font-medium text-text-primary">Style Fingerprint</span>
                    <p className="text-xs text-text-muted">Preserve unique writing patterns</p>
                  </div>
                  <button
                    onClick={() => setStyleFingerprint(!styleFingerprint)}
                    className={cn(
                      'relative h-6 w-11 rounded-full transition-colors',
                      styleFingerprint ? 'bg-primary-600' : 'bg-gray-300 dark:bg-gray-600',
                    )}
                  >
                    <span
                      className={cn(
                        'absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white transition-transform',
                        styleFingerprint ? 'translate-x-5' : 'translate-x-0',
                      )}
                    />
                  </button>
                </div>
              </div>
            )}
          </div>

          <Button
            fullWidth
            size="lg"
            disabled={!canHumanize}
            isLoading={isProcessing}
            onClick={handleHumanize}
            leftIcon={<Sparkles size={18} />}
          >
            {isProcessing ? 'Humanizing...' : 'Humanize Text'}
          </Button>
        </div>

        {/* Right Panel - Result */}
        <div className="space-y-4">
          {!result && !isProcessing && (
            <div className="flex min-h-[400px] flex-col items-center justify-center rounded-xl border border-border bg-surface p-8 text-center">
              <Sparkles size={48} className="mb-4 text-text-muted" />
              <h3 className="text-lg font-semibold text-text-primary">Ready to Humanize</h3>
              <p className="mt-2 max-w-sm text-sm text-text-muted">
                Enter your text and adjust settings. The humanized result will appear here.
              </p>
            </div>
          )}

          {isProcessing && (
            <div className="flex min-h-[400px] flex-col items-center justify-center rounded-xl border border-border bg-surface p-8">
              <Spinner size="lg" />
              <p className="mt-4 text-sm font-medium text-text-primary">Humanizing your text...</p>
              <p className="mt-1 text-xs text-text-muted">This may take a few moments.</p>
            </div>
          )}

          {result && (
            <>
              {/* AI Score Comparison */}
              <div className="rounded-xl border border-border bg-surface p-6">
                <h3 className="mb-4 text-sm font-semibold text-text-primary">AI Score Comparison</h3>
                <div className="flex items-center justify-center gap-8">
                  <div className="text-center">
                    <div
                      className={cn(
                        'mx-auto flex h-20 w-20 items-center justify-center rounded-full border-4',
                        result.original_ai_score > 70
                          ? 'border-red-500'
                          : result.original_ai_score > 40
                            ? 'border-yellow-500'
                            : 'border-green-500',
                      )}
                    >
                      <span className={cn('text-xl font-bold', getScoreColor(result.original_ai_score))}>
                        {formatPercentage(result.original_ai_score, 0)}
                      </span>
                    </div>
                    <p className="mt-2 text-xs text-text-muted">Before</p>
                  </div>

                  <div className="text-2xl text-text-muted">→</div>

                  <div className="text-center">
                    <div
                      className={cn(
                        'mx-auto flex h-20 w-20 items-center justify-center rounded-full border-4',
                        result.new_ai_score > 70
                          ? 'border-red-500'
                          : result.new_ai_score > 40
                            ? 'border-yellow-500'
                            : 'border-green-500',
                      )}
                    >
                      <span className={cn('text-xl font-bold', getScoreColor(result.new_ai_score))}>
                        {formatPercentage(result.new_ai_score, 0)}
                      </span>
                    </div>
                    <p className="mt-2 text-xs text-text-muted">After</p>
                  </div>
                </div>
              </div>

              {/* Diff View */}
              <div className="rounded-xl border border-border bg-surface p-6">
                <h3 className="mb-4 text-sm font-semibold text-text-primary">Before / After Comparison</h3>
                {renderDiffView()}
              </div>

              {/* Humanized Output */}
              <div className="rounded-xl border border-border bg-surface p-6">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-text-primary">Humanized Text</h3>
                  <span className="text-xs text-text-muted">{result.changes_count} changes made</span>
                </div>
                <div className="rounded-lg border border-border bg-background p-4 text-sm leading-relaxed text-text-primary">
                  {result.humanized_text}
                </div>
              </div>

              {/* Actions */}
              <div className="flex gap-3">
                <Button size="sm" leftIcon={<Copy size={14} />} onClick={handleCopy}>
                  Copy
                </Button>
                <Button variant="outline" size="sm" leftIcon={<Download size={14} />} onClick={handleDownload}>
                  Download
                </Button>
                <Button variant="ghost" size="sm" leftIcon={<RotateCcw size={14} />} onClick={handleReset}>
                  Start Over
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
