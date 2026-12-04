import apiClient from './client';

// ── Types ────────────────────────────────────────────────────────────────────

export interface SourceMatch {
  url: string;
  title: string;
  similarity_percent: number;
  matched_text: string;
  source_text: string;
}

export interface PlagiarismResult {
  id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  overall_similarity: number;
  sources: SourceMatch[];
  word_count: number;
  processing_time_ms: number | null;
  created_at: string;
}

export interface Claim {
  text: string;
  verdict: 'verified' | 'unverified' | 'false' | 'disputed';
  confidence: number;
  sources: string[];
  explanation: string;
}

export interface FactCheckResult {
  id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  claims: Claim[];
  overall_accuracy: number;
  processing_time_ms: number | null;
  created_at: string;
}

// ── API calls ────────────────────────────────────────────────────────────────

const PLAGIARISM = '/plagiarism';

export async function checkPlagiarism(text: string): Promise<PlagiarismResult> {
  const res = await apiClient.post<PlagiarismResult>(`${PLAGIARISM}/check/`, { text });
  return res.data;
}

export async function getPlagiarismResult(id: string): Promise<PlagiarismResult> {
  const res = await apiClient.get<PlagiarismResult>(`${PLAGIARISM}/results/${id}/`);
  return res.data;
}

export async function checkFacts(text: string): Promise<FactCheckResult> {
  const res = await apiClient.post<FactCheckResult>(
    `${PLAGIARISM}/factcheck/check/`,
    { text },
  );
  return res.data;
}

export async function getFactCheckResult(id: string): Promise<FactCheckResult> {
  const res = await apiClient.get<FactCheckResult>(
    `${PLAGIARISM}/factcheck/results/${id}/`,
  );
  return res.data;
}
