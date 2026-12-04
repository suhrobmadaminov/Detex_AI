import apiClient from './client';
import type { PaginatedResponse, PaginationParams } from './types';

// ── Types ────────────────────────────────────────────────────────────────────

export type MediaType = 'video' | 'audio' | 'image';
export type MediaStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface FrameScore {
  timestamp: number;
  score: number;
  label: string;
}

export interface MediaScan {
  id: string;
  media_type: MediaType;
  status: MediaStatus;
  filename: string;
  file_size: number;
  duration_seconds: number | null;
  overall_score: number;
  classification: string;
  confidence: number;
  frame_scores?: FrameScore[];
  spectrogram_url?: string;
  heatmap_url?: string;
  processing_time_ms: number | null;
  created_at: string;
}

// ── API calls ────────────────────────────────────────────────────────────────

const MEDIA = '/v1/media';

async function uploadMedia(endpoint: string, file: File): Promise<MediaScan> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await apiClient.post<MediaScan>(endpoint, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 300_000,
  });
  return res.data;
}

export async function analyzeVideo(file: File): Promise<MediaScan> {
  return uploadMedia(`${MEDIA}/video/`, file);
}

export async function analyzeAudio(file: File): Promise<MediaScan> {
  return uploadMedia(`${MEDIA}/audio/`, file);
}

export async function analyzeImage(file: File): Promise<MediaScan> {
  return uploadMedia(`${MEDIA}/image/`, file);
}

export async function getMediaScan(id: string): Promise<MediaScan> {
  const res = await apiClient.get<MediaScan>(`${MEDIA}/scans/${id}/`);
  return res.data;
}

export async function getMediaScans(
  params?: PaginationParams & { media_type?: MediaType },
): Promise<PaginatedResponse<MediaScan>> {
  const res = await apiClient.get<PaginatedResponse<MediaScan>>(
    `${MEDIA}/scans/`,
    { params },
  );
  return res.data;
}
