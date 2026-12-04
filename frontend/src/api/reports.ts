import apiClient from './client';

// ── Types ────────────────────────────────────────────────────────────────────

export interface Report {
  id: string;
  scan_id: string;
  format: 'pdf' | 'html';
  status: 'generating' | 'ready' | 'failed';
  download_url: string | null;
  share_url: string | null;
  created_at: string;
}

export interface Certificate {
  id: string;
  hash: string;
  scan_id: string;
  holder_name: string;
  classification: string;
  ai_percentage: number;
  human_percentage: number;
  issued_at: string;
  verified: boolean;
}

export interface CreateCertificateRequest {
  scan_id: string;
  holder_name: string;
}

// ── API calls ────────────────────────────────────────────────────────────────

const REPORTS = '/reports';

export async function generateReport(scanId: string): Promise<Report> {
  const res = await apiClient.post<Report>(
    `${REPORTS}/generate/${scanId}/`,
    { scan_id: scanId },
  );
  return res.data;
}

export async function downloadReport(id: string): Promise<Blob> {
  const res = await apiClient.get(`${REPORTS}/${id}/download/`, {
    responseType: 'blob',
  });
  return res.data as Blob;
}

export async function shareReport(id: string): Promise<{ share_url: string }> {
  const res = await apiClient.post<{ share_url: string }>(`${REPORTS}/${id}/share/`);
  return res.data;
}

export async function verifyCertificate(hash: string): Promise<Certificate> {
  const res = await apiClient.get<Certificate>(`${REPORTS}/verify/${hash}/`);
  return res.data;
}

export async function createCertificate(data: CreateCertificateRequest): Promise<Certificate> {
  const res = await apiClient.post<Certificate>(`${REPORTS}/certificate/`, data);
  return res.data;
}
