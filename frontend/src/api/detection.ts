import apiClient from './client';
import type {
  PaginatedResponse,
  Scan,
  ScanListParams,
  ScanResult,
} from './types';

const DETECTION = '/detection';

export async function scanText(
  text: string,
  language?: string,
): Promise<Scan> {
  const res = await apiClient.post<Scan>(`${DETECTION}/scan/text/`, {
    text,
    ...(language && { language }),
  });
  return res.data;
}

export async function scanFile(
  file: File,
  language?: string,
): Promise<Scan> {
  const formData = new FormData();
  formData.append('file', file);
  if (language) {
    formData.append('language', language);
  }

  const res = await apiClient.post<Scan>(`${DETECTION}/scan/file/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120_000, // file uploads may take longer
  });
  return res.data;
}

export async function scanURL(
  url: string,
  language?: string,
): Promise<Scan> {
  const res = await apiClient.post<Scan>(`${DETECTION}/scan/url/`, {
    url,
    ...(language && { language }),
  });
  return res.data;
}

export async function getScans(
  params?: ScanListParams,
): Promise<PaginatedResponse<Scan>> {
  const res = await apiClient.get<PaginatedResponse<Scan>>(
    `${DETECTION}/scans/`,
    { params },
  );
  return res.data;
}

export async function getScan(id: string): Promise<Scan> {
  const res = await apiClient.get<Scan>(`${DETECTION}/scans/${id}/`);
  return res.data;
}

export async function getScanResult(id: string): Promise<ScanResult> {
  const res = await apiClient.get<ScanResult>(
    `${DETECTION}/scans/${id}/result/`,
  );
  return res.data;
}
