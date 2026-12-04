import apiClient from './client';

// ── Types ────────────────────────────────────────────────────────────────────

export interface ReadabilityScores {
  flesch_reading_ease: number;
  flesch_kincaid_grade: number;
  gunning_fog: number;
  coleman_liau: number;
  smog_index: number;
  ari: number;
  grade_level: string;
  reading_time_minutes: number;
}

export interface GrammarError {
  message: string;
  context: string;
  offset: number;
  length: number;
  suggestion: string;
  rule_id: string;
  category: string;
}

export interface GrammarResult {
  errors: GrammarError[];
  corrected_text: string;
  error_count: number;
}

export interface SEOResult {
  score: number;
  keyword_density: Record<string, number>;
  heading_structure: { tag: string; text: string }[];
  meta_description_quality: number;
  word_count: number;
  suggestions: string[];
}

export interface GEOResult {
  score: number;
  structured_data_score: number;
  faq_readiness: number;
  citation_score: number;
  entity_coverage: number;
  suggestions: string[];
}

// ── API calls ────────────────────────────────────────────────────────────────

const OPTIMIZER = '/v1/optimizer';

export async function checkReadability(text: string): Promise<ReadabilityScores> {
  const res = await apiClient.post<ReadabilityScores>(`${OPTIMIZER}/readability/`, { text });
  return res.data;
}

export async function checkGrammar(text: string, lang?: string): Promise<GrammarResult> {
  const res = await apiClient.post<GrammarResult>(`${OPTIMIZER}/grammar/`, {
    text,
    ...(lang && { language: lang }),
  });
  return res.data;
}

export async function analyzeSEO(text: string): Promise<SEOResult> {
  const res = await apiClient.post<SEOResult>(`${OPTIMIZER}/seo/`, { text });
  return res.data;
}

export async function analyzeGEO(text: string): Promise<GEOResult> {
  const res = await apiClient.post<GEOResult>(`${OPTIMIZER}/geo/`, { text });
  return res.data;
}
