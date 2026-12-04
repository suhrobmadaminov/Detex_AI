import apiClient from './client';
import type { PaginatedResponse, PaginationParams } from './types';

// ── Types ────────────────────────────────────────────────────────────────────

export type NotificationType = 'scan_complete' | 'humanize_complete' | 'usage_warning' | 'billing' | 'system';

export interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  message: string;
  is_read: boolean;
  action_url: string | null;
  created_at: string;
}

export interface NotificationPreferences {
  email_scan_complete: boolean;
  email_usage_warning: boolean;
  email_billing: boolean;
  push_scan_complete: boolean;
  push_usage_warning: boolean;
  push_billing: boolean;
}

// ── API calls ────────────────────────────────────────────────────────────────

const NOTIFICATIONS = '/v1/notifications';

export async function getNotifications(
  params?: PaginationParams,
): Promise<PaginatedResponse<Notification>> {
  const res = await apiClient.get<PaginatedResponse<Notification>>(
    `${NOTIFICATIONS}/`,
    { params },
  );
  return res.data;
}

export async function markRead(ids: string[]): Promise<void> {
  await apiClient.post(`${NOTIFICATIONS}/mark-read/`, { ids });
}

export async function markAllRead(): Promise<void> {
  await apiClient.post(`${NOTIFICATIONS}/mark-all-read/`);
}

export async function getUnreadCount(): Promise<{ count: number }> {
  const res = await apiClient.get<{ count: number }>(`${NOTIFICATIONS}/unread-count/`);
  return res.data;
}

export async function getPreferences(): Promise<NotificationPreferences> {
  const res = await apiClient.get<NotificationPreferences>(`${NOTIFICATIONS}/preferences/`);
  return res.data;
}

export async function updatePreferences(
  data: Partial<NotificationPreferences>,
): Promise<NotificationPreferences> {
  const res = await apiClient.patch<NotificationPreferences>(
    `${NOTIFICATIONS}/preferences/`,
    data,
  );
  return res.data;
}
