import { useState } from 'react';
import toast from 'react-hot-toast';
import { BookOpen, SpellCheck, Search, Globe, ArrowRight, CheckCircle, AlertTriangle } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Spinner } from '@/components/common/Spinner';
import { cn } from '@/utils/helpers';

type OptimizerTab = 'readability' | 'grammar' | 'seo' | 'geo';

interface ReadabilityMetrics {
  flesch_score: number;
  grade_level: string;
  avg_sentence_length: number;
  avg_word_length: number;
  passive_voice_count: number;
  suggestions: string[];
}

interface GrammarIssue {
  text: string;
  suggestion: string;
  type: 'grammar' | 'spelling' | 'punctuation' | 'style';
  position: number;
}

interface SEOMetrics {
  keyword_density: Record<string, number>;
  title_tag_suggestion: string;
  meta_description_suggestion: string;
  heading_suggestions: string[];
  word_count_assessment: string;
  suggestions: string[];
}

interface GEOMetrics {
  generative_engine_readiness: number;
  structure_score: number;
  citation_score: number;
  authority_signals: string[];
  suggestions: string[];
}

type OptimizerResult = {
  readability?: ReadabilityMetrics;
  grammar?: { issues: GrammarIssue[]; corrected_text: string };
  seo?: SEOMetrics;
  geo?: GEOMetrics;
};

export default function Optimizer() {
  const [activeTab, setActiveTab] = useState<OptimizerTab>('readability');
  const [text, setText] = useState('');
  const [keyword, setKeyword] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState<OptimizerResult | null>(null);

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const canAnalyze = wordCount >= 10;

  const tabs: Array<{ key: OptimizerTab; label: string; icon: typeof BookOpen }> = [
    { key: 'readability', label: 'Readability', icon: BookOpen },
    { key: 'grammar', label: 'Grammar', icon: SpellCheck },
    { key: 'seo', label: 'SEO', icon: Search },
    { key: 'geo', label: 'GEO', icon: Globe },
  ];

  const handleAnalyze = async () => {
    if (!canAnalyze) return;
    setIsAnalyzing(true);
    setResult(null);

    try {
      const response = await fetch(`/api/v1/optimizer/${activeTab}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, keyword: keyword || undefined }),
      });

      if (response.ok) {
        const data = await response.json();
        setResult({ [activeTab]: data });
      }
    } catch {
      toast.error('Analysis failed. Please try again.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleTabChange = (tab: OptimizerTab) => {
    setActiveTab(tab);
    setResult(null);
  };

  const getFleschLabel = (score: number) => {
    if (score >= 90) return 'Very Easy';
    if (score >= 80) return 'Easy';
    if (score >= 70) return 'Fairly Easy';
    if (score >= 60) return 'Standard';
    if (score >= 50) return 'Fairly Difficult';
    if (score >= 30) return 'Difficult';
    return 'Very Difficult';
  };

  const getFleschColor = (score: number) => {
    if (score >= 70) return 'text-green-600';
    if (score >= 50) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">Content Optimizer</h1>
        <p className="mt-1 text-sm text-text-muted">
          Improve your content's readability, grammar, SEO, and generative engine optimization.
        </p>
      </div>

      {/* Tabs */}
      <div className="mb-6 flex gap-1 rounded-lg bg-gray-100 p-1 dark:bg-gray-800">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => handleTabChange(tab.key)}
            className={cn(
              'flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-sm font-medium transition-colors',
              activeTab === tab.key
                ? 'bg-surface text-text-primary shadow-sm'
                : 'text-text-muted hover:text-text-secondary',
            )}
          >
            <tab.icon size={16} />
            {tab.label}
          </button>
        ))}
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_1fr]">
        {/* Input */}
        <div className="space-y-4">
          <div className="rounded-xl border border-border bg-surface p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-text-primary">Input Text</h2>
              <span className="text-xs text-text-muted">{wordCount} words</span>
            </div>

            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste your content here (minimum 10 words)..."
              className="min-h-[300px] w-full resize-none rounded-lg border border-border bg-background p-4 text-sm text-text-primary placeholder:text-text-muted focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
              disabled={isAnalyzing}
            />

            {(activeTab === 'seo' || activeTab === 'geo') && (
              <input
                type="text"
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
                placeholder="Target keyword (optional)"
                className="mt-3 w-full rounded-lg border border-border bg-background px-4 py-2.5 text-sm placeholder:text-text-muted focus:border-primary-500 focus:outline-none"
              />
            )}

            <Button
              className="mt-4"
              fullWidth
              size="lg"
              disabled={!canAnalyze}
              isLoading={isAnalyzing}
              onClick={handleAnalyze}
            >
              {isAnalyzing ? 'Analyzing...' : `Analyze ${tabs.find((t) => t.key === activeTab)?.label}`}
            </Button>
          </div>
        </div>

        {/* Results */}
        <div className="rounded-xl border border-border bg-surface p-6">
          {!result && !isAnalyzing && (
            <div className="flex min-h-[400px] flex-col items-center justify-center text-center">
              {tabs.map((tab) =>
                tab.key === activeTab ? (
                  <tab.icon key={tab.key} size={48} className="mb-4 text-text-muted" />
                ) : null,
              )}
              <h3 className="text-lg font-semibold text-text-primary">{tabs.find((t) => t.key === activeTab)?.label} Analysis</h3>
              <p className="mt-2 max-w-sm text-sm text-text-muted">
                Paste your text and click analyze to get detailed optimization recommendations.
              </p>
            </div>
          )}

          {isAnalyzing && (
            <div className="flex min-h-[400px] flex-col items-center justify-center">
              <Spinner size="lg" />
              <p className="mt-4 text-sm font-medium text-text-primary">Analyzing your content...</p>
            </div>
          )}

          {/* Readability Results */}
          {result?.readability && (
            <div className="space-y-5">
              <h3 className="text-sm font-semibold text-text-primary">Readability Metrics</h3>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Flesch Score</p>
                  <p className={cn('text-2xl font-bold', getFleschColor(result.readability.flesch_score))}>
                    {result.readability.flesch_score}
                  </p>
                  <p className="text-xs text-text-muted">{getFleschLabel(result.readability.flesch_score)}</p>
                </div>
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Grade Level</p>
                  <p className="text-2xl font-bold text-text-primary">{result.readability.grade_level}</p>
                </div>
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Avg Sentence Length</p>
                  <p className="text-2xl font-bold text-text-primary">{result.readability.avg_sentence_length}</p>
                  <p className="text-xs text-text-muted">words</p>
                </div>
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Passive Voice</p>
                  <p className="text-2xl font-bold text-text-primary">{result.readability.passive_voice_count}</p>
                  <p className="text-xs text-text-muted">instances</p>
                </div>
              </div>

              {result.readability.suggestions.length > 0 && (
                <div>
                  <h4 className="mb-2 text-sm font-medium text-text-primary">Suggestions</h4>
                  <ul className="space-y-2">
                    {result.readability.suggestions.map((s, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-text-muted">
                        <ArrowRight size={14} className="mt-0.5 shrink-0 text-primary-500" />
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* Grammar Results */}
          {result?.grammar && (
            <div className="space-y-5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-text-primary">Grammar Check</h3>
                <span className="text-xs text-text-muted">
                  {result.grammar.issues.length} issue{result.grammar.issues.length !== 1 ? 's' : ''} found
                </span>
              </div>

              {result.grammar.issues.length === 0 && (
                <div className="rounded-lg bg-green-50 p-4 text-center text-sm text-green-700 dark:bg-green-900/20 dark:text-green-400">
                  <CheckCircle size={20} className="mx-auto mb-2" />
                  No grammar issues found. Your text looks great!
                </div>
              )}

              {result.grammar.issues.length > 0 && (
                <div className="max-h-[400px] space-y-3 overflow-y-auto">
                  {result.grammar.issues.map((issue, i) => (
                    <div key={i} className="rounded-lg border border-border bg-background p-3">
                      <div className="flex items-start gap-2">
                        <AlertTriangle size={14} className="mt-0.5 shrink-0 text-yellow-500" />
                        <div className="flex-1">
                          <span
                            className={cn(
                              'inline-block rounded px-1.5 py-0.5 text-xs font-medium capitalize',
                              issue.type === 'grammar'
                                ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                                : issue.type === 'spelling'
                                  ? 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400'
                                  : 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
                            )}
                          >
                            {issue.type}
                          </span>
                          <p className="mt-1 text-sm text-text-primary">
                            <span className="line-through text-red-500">{issue.text}</span>
                            {' → '}
                            <span className="text-green-600">{issue.suggestion}</span>
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {result.grammar.corrected_text && (
                <div>
                  <h4 className="mb-2 text-sm font-medium text-text-primary">Corrected Text</h4>
                  <div className="rounded-lg border border-border bg-background p-4 text-sm leading-relaxed text-text-primary">
                    {result.grammar.corrected_text}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* SEO Results */}
          {result?.seo && (
            <div className="space-y-5">
              <h3 className="text-sm font-semibold text-text-primary">SEO Analysis</h3>

              <div className="space-y-3">
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs font-medium text-text-muted">Suggested Title Tag</p>
                  <p className="mt-1 text-sm font-medium text-primary-600">
                    {result.seo.title_tag_suggestion}
                  </p>
                </div>

                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs font-medium text-text-muted">Suggested Meta Description</p>
                  <p className="mt-1 text-sm text-text-primary">
                    {result.seo.meta_description_suggestion}
                  </p>
                </div>

                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs font-medium text-text-muted">Word Count</p>
                  <p className="mt-1 text-sm text-text-primary">{result.seo.word_count_assessment}</p>
                </div>

                {Object.keys(result.seo.keyword_density).length > 0 && (
                  <div className="rounded-lg border border-border bg-background p-4">
                    <p className="mb-2 text-xs font-medium text-text-muted">Keyword Density</p>
                    <div className="space-y-1">
                      {Object.entries(result.seo.keyword_density).map(([kw, density]) => (
                        <div key={kw} className="flex items-center justify-between text-sm">
                          <span className="text-text-primary">{kw}</span>
                          <span className="text-text-muted">{(density * 100).toFixed(1)}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {result.seo.suggestions.length > 0 && (
                <div>
                  <h4 className="mb-2 text-sm font-medium text-text-primary">Recommendations</h4>
                  <ul className="space-y-2">
                    {result.seo.suggestions.map((s, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-text-muted">
                        <ArrowRight size={14} className="mt-0.5 shrink-0 text-primary-500" />
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* GEO Results */}
          {result?.geo && (
            <div className="space-y-5">
              <h3 className="text-sm font-semibold text-text-primary">GEO Analysis</h3>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">GE Readiness</p>
                  <p className="text-2xl font-bold text-text-primary">
                    {result.geo.generative_engine_readiness}%
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Structure Score</p>
                  <p className="text-2xl font-bold text-text-primary">{result.geo.structure_score}%</p>
                </div>
                <div className="col-span-2 rounded-lg border border-border bg-background p-4">
                  <p className="text-xs text-text-muted">Citation Score</p>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                    <div
                      className="h-full rounded-full bg-primary-500 transition-all"
                      style={{ width: `${result.geo.citation_score}%` }}
                    />
                  </div>
                  <p className="mt-1 text-right text-xs text-text-muted">{result.geo.citation_score}%</p>
                </div>
              </div>

              {result.geo.authority_signals.length > 0 && (
                <div>
                  <h4 className="mb-2 text-sm font-medium text-text-primary">Authority Signals Found</h4>
                  <div className="flex flex-wrap gap-2">
                    {result.geo.authority_signals.map((signal, i) => (
                      <span
                        key={i}
                        className="rounded-full bg-primary-100 px-3 py-1 text-xs font-medium text-primary-700 dark:bg-primary-900/30 dark:text-primary-400"
                      >
                        {signal}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {result.geo.suggestions.length > 0 && (
                <div>
                  <h4 className="mb-2 text-sm font-medium text-text-primary">Recommendations</h4>
                  <ul className="space-y-2">
                    {result.geo.suggestions.map((s, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-text-muted">
                        <ArrowRight size={14} className="mt-0.5 shrink-0 text-primary-500" />
                        {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
