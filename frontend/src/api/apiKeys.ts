import apiClient from './client';

// ── Types ────────────────────────────────────────────────────────────────────

export interface APIKey {
  id: string;
  name: string;
  key: string;
  prefix: string;
  is_active: boolean;
  last_used_at: string | null;
  created_at: string;
  expires_at: string | null;
}

export interface APIKeyUsage {
  key_id: string;
  requests_today: number;
  requests_this_month: number;
  total_requests: number;
  last_request_at: string | null;
  daily_history: { date: string; count: number }[];
}

// ── API calls ────────────────────────────────────────────────────────────────

const API_KEYS = '/v1/api-keys';

export async function createAPIKey(name: string): Promise<APIKey> {
  const res = await apiClient.post<APIKey>(`${API_KEYS}/`, { name });
  return res.data;
}

export async function listAPIKeys(): Promise<APIKey[]> {
  const res = await apiClient.get<APIKey[]>(`${API_KEYS}/`);
  return res.data;
}

export async function revokeAPIKey(id: string): Promise<void> {
  await apiClient.delete(`${API_KEYS}/${id}/`);
}

export async function getAPIKeyUsage(id: string): Promise<APIKeyUsage> {
  const res = await apiClient.get<APIKeyUsage>(`${API_KEYS}/${id}/usage/`);
  return res.data;
}
