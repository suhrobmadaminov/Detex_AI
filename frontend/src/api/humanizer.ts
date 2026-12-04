import apiClient from './client';
import type { PaginatedResponse, PaginationParams } from './types';

// ── Types ────────────────────────────────────────────────────────────────────

export interface HumanizeRequest {
  text: string;
  readability?: 'simple' | 'moderate' | 'advanced';
  purpose?: 'general' | 'academic' | 'creative' | 'business';
  intensity?: 'light' | 'medium' | 'aggressive';
  language?: string;
  use_style_fingerprint?: boolean;
}

export interface HumanizeResult {
  id: string;
  original_text: string;
  humanized_text: string;
  original_ai_score: number;
  humanized_ai_score: number;
  human_score: number;
  iterations_used: number;
  readability_score: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  created_at: string;
}

export interface StyleFingerprint {
  id: string;
  sample_count: number;
  status: 'building' | 'ready' | 'failed';
  created_at: string;
  updated_at: string;
}

// ── API calls ────────────────────────────────────────────────────────────────

const HUMANIZER = '/humanizer';

export async function humanizeText(data: HumanizeRequest): Promise<HumanizeResult> {
  const res = await apiClient.post<HumanizeResult>(`${HUMANIZER}/text/`, data);
  return res.data;
}

export async function getHumanizeResult(id: string): Promise<HumanizeResult> {
  const res = await apiClient.get<HumanizeResult>(`${HUMANIZER}/requests/${id}/`);
  return res.data;
}

export async function getHumanizeHistory(
  params?: PaginationParams,
): Promise<PaginatedResponse<HumanizeResult>> {
  const res = await apiClient.get<PaginatedResponse<HumanizeResult>>(
    `${HUMANIZER}/requests/`,
    { params },
  );
  return res.data;
}

export async function uploadStyleSamples(texts: string[]): Promise<StyleFingerprint> {
  const res = await apiClient.post<StyleFingerprint>(`${HUMANIZER}/style/upload/`, {
    texts,
  });
  return res.data;
}

export async function getStyleFingerprint(): Promise<StyleFingerprint> {
  const res = await apiClient.get<StyleFingerprint>(`${HUMANIZER}/style/`);
  return res.data;
}

export async function deleteStyleFingerprint(): Promise<void> {
  await apiClient.delete(`${HUMANIZER}/style/`);
}
