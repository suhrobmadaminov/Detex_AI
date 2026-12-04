import { useState, useRef, useCallback, useEffect } from 'react';
import toast from 'react-hot-toast';
import { Search, CheckCircle, XCircle, AlertTriangle, ExternalLink } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Spinner } from '@/components/common/Spinner';
import { cn } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';

type PlagiarismTab = 'plagiarism' | 'factcheck';

interface MatchedSource {
  url: string;
  title: string;
  similarity: number;
  matched_text: string;
}

interface PlagiarismResult {
  overall_similarity: number;
  unique_percentage: number;
  sources: MatchedSource[];
}

interface Claim {
  text: string;
  status: 'verified' | 'unverified' | 'contradicted';
  sources: Array<{ title: string; url: string }>;
  explanation: string;
}

interface FactCheckResult {
  claims: Claim[];
  overall_reliability: number;
}

export default function Plagiarism() {
  const [activeTab, setActiveTab] = useState<PlagiarismTab>('plagiarism');
  const [text, setText] = useState('');
  const [isChecking, setIsChecking] = useState(false);
  const [plagiarismResult, setPlagiarismResult] = useState<PlagiarismResult | null>(null);
  const [factCheckResult, setFactCheckResult] = useState<FactCheckResult | null>(null);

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
  const canCheck = wordCount >= 20;

  const handleCheck = useCallback(async () => {
    if (!canCheck) return;

    // Clear any existing polling timeout
    if (pollTimeoutRef.current) {
      clearTimeout(pollTimeoutRef.current);
      pollTimeoutRef.current = null;
    }

    setIsChecking(true);
    setPlagiarismResult(null);
    setFactCheckResult(null);

    const endpoint =
      activeTab === 'plagiarism'
        ? '/api/v1/plagiarism/check/'
        : '/api/v1/factcheck/verify/';

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });

      if (response.ok) {
        const task = await response.json();
        const pollResult = async () => {
          const res = await fetch(
            activeTab === 'plagiarism'
              ? `/api/v1/plagiarism/tasks/${task.id}/result/`
              : `/api/v1/factcheck/tasks/${task.id}/result/`,
          );
          const data = await res.json();
          if (data.status === 'completed' || data.sources || data.claims) {
            if (activeTab === 'plagiarism') {
              setPlagiarismResult(data);
            } else {
              setFactCheckResult(data);
            }
            setIsChecking(false);
            pollTimeoutRef.current = null;
          } else {
            pollTimeoutRef.current = setTimeout(pollResult, 1500);
          }
        };
        pollTimeoutRef.current = setTimeout(pollResult, 2000);
      }
    } catch {
      toast.error('Check failed. Please try again.');
      setIsChecking(false);
    }
  }, [canCheck, activeTab, text]);

  const handleTabChange = (tab: PlagiarismTab) => {
    setActiveTab(tab);
    setPlagiarismResult(null);
    setFactCheckResult(null);
  };

  const getClaimIcon = (status: string) => {
    switch (status) {
      case 'verified':
        return <CheckCircle size={18} className="text-green-500" />;
      case 'contradicted':
        return <XCircle size={18} className="text-red-500" />;
      default:
        return <AlertTriangle size={18} className="text-yellow-500" />;
    }
  };

  const getClaimBadgeClass = (status: string) => {
    switch (status) {
      case 'verified':
        return 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400';
      case 'contradicted':
        return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400';
      default:
        return 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400';
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">Plagiarism & Fact Check</h1>
        <p className="mt-1 text-sm text-text-muted">
          Check text for plagiarism or verify factual claims against reliable sources.
        </p>
      </div>

      {/* Tabs */}
      <div className="mb-6 flex gap-1 rounded-lg bg-gray-100 p-1 dark:bg-gray-800">
        <button
          onClick={() => handleTabChange('plagiarism')}
          className={cn(
            'flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-sm font-medium transition-colors',
            activeTab === 'plagiarism'
              ? 'bg-surface text-text-primary shadow-sm'
              : 'text-text-muted hover:text-text-secondary',
          )}
        >
          <Search size={16} />
          Plagiarism Check
        </button>
        <button
          onClick={() => handleTabChange('factcheck')}
          className={cn(
            'flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-sm font-medium transition-colors',
            activeTab === 'factcheck'
              ? 'bg-surface text-text-primary shadow-sm'
              : 'text-text-muted hover:text-text-secondary',
          )}
        >
          <CheckCircle size={16} />
          Fact Check
        </button>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_1fr]">
        {/* Input */}
        <div className="rounded-xl border border-border bg-surface p-6">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-text-primary">Input Text</h2>
            <span className="text-xs text-text-muted">{wordCount} words</span>
          </div>

          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={
              activeTab === 'plagiarism'
                ? 'Paste text to check for plagiarism (min 20 words)...'
                : 'Paste text containing claims to verify (min 20 words)...'
            }
            className="min-h-[300px] w-full resize-none rounded-lg border border-border bg-background p-4 text-sm text-text-primary placeholder:text-text-muted focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
            disabled={isChecking}
          />

          <Button
            className="mt-4"
            fullWidth
            size="lg"
            disabled={!canCheck}
            isLoading={isChecking}
            onClick={handleCheck}
            leftIcon={activeTab === 'plagiarism' ? <Search size={18} /> : <CheckCircle size={18} />}
          >
            {isChecking
              ? 'Checking...'
              : activeTab === 'plagiarism'
                ? 'Check Plagiarism'
                : 'Verify Facts'}
          </Button>
        </div>

        {/* Results */}
        <div className="rounded-xl border border-border bg-surface p-6">
          {!plagiarismResult && !factCheckResult && !isChecking && (
            <div className="flex min-h-[400px] flex-col items-center justify-center text-center">
              {activeTab === 'plagiarism' ? (
                <Search size={48} className="mb-4 text-text-muted" />
              ) : (
                <CheckCircle size={48} className="mb-4 text-text-muted" />
              )}
              <h3 className="text-lg font-semibold text-text-primary">
                {activeTab === 'plagiarism' ? 'Plagiarism Checker' : 'Fact Checker'}
              </h3>
              <p className="mt-2 max-w-sm text-sm text-text-muted">
                {activeTab === 'plagiarism'
                  ? 'Paste your text to check for matching content across the web.'
                  : 'Paste text with factual claims to verify their accuracy.'}
              </p>
            </div>
          )}

          {isChecking && (
            <div className="flex min-h-[400px] flex-col items-center justify-center">
              <Spinner size="lg" />
              <p className="mt-4 text-sm font-medium text-text-primary">
                {activeTab === 'plagiarism' ? 'Scanning sources...' : 'Verifying claims...'}
              </p>
            </div>
          )}

          {/* Plagiarism Results */}
          {plagiarismResult && (
            <div className="space-y-6">
              <div className="text-center">
                <div
                  className={cn(
                    'mx-auto flex h-28 w-28 items-center justify-center rounded-full border-8',
                    plagiarismResult.overall_similarity > 30
                      ? 'border-red-500'
                      : plagiarismResult.overall_similarity > 10
                        ? 'border-yellow-500'
                        : 'border-green-500',
                  )}
                >
                  <span className="text-2xl font-bold text-text-primary">
                    {formatPercentage(plagiarismResult.unique_percentage, 0)}
                  </span>
                </div>
                <p className="mt-2 text-sm text-text-muted">Unique Content</p>
                <p className="mt-1 text-xs text-text-muted">
                  {formatPercentage(plagiarismResult.overall_similarity, 1)} similar to existing sources
                </p>
              </div>

              {plagiarismResult.sources.length > 0 && (
                <div>
                  <h3 className="mb-3 text-sm font-semibold text-text-primary">
                    Matched Sources ({plagiarismResult.sources.length})
                  </h3>
                  <div className="space-y-3">
                    {plagiarismResult.sources.map((source, i) => (
                      <div key={i} className="rounded-lg border border-border bg-background p-4">
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex-1">
                            <a
                              href={source.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="flex items-center gap-1 text-sm font-medium text-primary-600 hover:underline"
                            >
                              {source.title}
                              <ExternalLink size={12} />
                            </a>
                            <p className="mt-1 text-xs text-text-muted line-clamp-2">
                              "{source.matched_text}"
                            </p>
                          </div>
                          <span
                            className={cn(
                              'shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold',
                              source.similarity > 50
                                ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                                : 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
                            )}
                          >
                            {formatPercentage(source.similarity, 0)} match
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {plagiarismResult.sources.length === 0 && (
                <div className="rounded-lg bg-green-50 p-4 text-center text-sm text-green-700 dark:bg-green-900/20 dark:text-green-400">
                  <CheckCircle size={20} className="mx-auto mb-2" />
                  No plagiarism detected. Your content appears to be original.
                </div>
              )}
            </div>
          )}

          {/* Fact Check Results */}
          {factCheckResult && (
            <div className="space-y-6">
              <div className="text-center">
                <p className="text-sm text-text-muted">Overall Reliability</p>
                <div className="mt-2 h-3 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                  <div
                    className={cn(
                      'h-full rounded-full transition-all',
                      factCheckResult.overall_reliability > 70
                        ? 'bg-green-500'
                        : factCheckResult.overall_reliability > 40
                          ? 'bg-yellow-500'
                          : 'bg-red-500',
                    )}
                    style={{ width: `${factCheckResult.overall_reliability}%` }}
                  />
                </div>
                <p className="mt-1 text-lg font-bold text-text-primary">
                  {formatPercentage(factCheckResult.overall_reliability, 0)}
                </p>
              </div>

              <div>
                <h3 className="mb-3 text-sm font-semibold text-text-primary">
                  Claims ({factCheckResult.claims.length})
                </h3>
                <div className="space-y-3">
                  {factCheckResult.claims.map((claim, i) => (
                    <div key={i} className="rounded-lg border border-border bg-background p-4">
                      <div className="flex items-start gap-3">
                        {getClaimIcon(claim.status)}
                        <div className="flex-1">
                          <p className="text-sm font-medium text-text-primary">"{claim.text}"</p>
                          <span
                            className={cn(
                              'mt-2 inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize',
                              getClaimBadgeClass(claim.status),
                            )}
                          >
                            {claim.status}
                          </span>
                          <p className="mt-2 text-xs text-text-muted">{claim.explanation}</p>
                          {claim.sources.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-2">
                              {claim.sources.map((src, j) => (
                                <a
                                  key={j}
                                  href={src.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center gap-1 text-xs text-primary-600 hover:underline"
                                >
                                  {src.title}
                                  <ExternalLink size={10} />
                                </a>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
