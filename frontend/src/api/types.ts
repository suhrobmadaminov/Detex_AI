// ── User & Auth ──────────────────────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  avatar: string | null;
  language: string;
  timezone: string;
  is_email_verified: boolean;
  total_scans: number;
  total_humanizations: number;
  plan_name: string;
  created_at: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
  message?: string;
}

// ── Detection & Scanning ─────────────────────────────────────────────────────

export type ScanType = 'text' | 'file' | 'url';
export type ScanStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type Classification = 'ai' | 'human' | 'mixed';

export interface Scan {
  id: string;
  scan_type: ScanType;
  status: ScanStatus;
  word_count: number;
  character_count: number;
  language_detected: string | null;
  processing_time_ms: number | null;
  original_filename: string | null;
  created_at: string;
}

export interface SentenceScore {
  text: string;
  index: number;
  score: number;
  label: string;
  layer_scores?: Record<string, number>;
}

export interface WordHighlight {
  word: string;
  sentence_index: number;
  word_index: number;
  ai_probability: number;
  reason: string;
}

export interface LayerDetail {
  name: string;
  score: number;
  weight: number;
  details?: Record<string, unknown>;
}

export interface ScanResult {
  id: string;
  scan_id: string;
  ai_percentage: number;
  human_percentage: number;
  classification: Classification;
  confidence: number;
  sentence_scores: SentenceScore[];
  word_highlights: WordHighlight[];
  layer_details: LayerDetail[];
  processing_time_ms: number;
  created_at: string;
}

// ── Billing & Subscription ───────────────────────────────────────────────────

export interface Plan {
  id: string;
  name: string;
  display_name: string;
  description: string;
  price_monthly: number;
  price_yearly: number;
  scans_per_day: number;
  words_per_month: number;
  has_humanizer: boolean;
  has_media_analysis: boolean;
  has_api_access: boolean;
  has_priority_support: boolean;
  max_file_size_mb: number;
  max_text_length: number;
  is_active: boolean;
}

export type SubscriptionStatus =
  | 'active'
  | 'canceled'
  | 'past_due'
  | 'trialing'
  | 'expired';

export type BillingPeriod = 'monthly' | 'yearly';

export interface Subscription {
  id: string;
  plan: Plan;
  status: SubscriptionStatus;
  billing_period: BillingPeriod;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
}

export interface Usage {
  scans_today: number;
  scans_limit_daily: number;
  words_this_month: number;
  words_limit_monthly: number;
  humanizations_today: number;
  humanizations_limit_daily: number;
  reset_date: string;
}

export interface Invoice {
  id: string;
  amount: number;
  currency: string;
  status: string;
  billing_period: BillingPeriod;
  created_at: string;
  pdf_url: string | null;
}

export interface SubscribeResponse {
  subscription: Subscription;
  checkout_url?: string;
  message?: string;
}

export interface PromoResponse {
  discount_percent: number;
  valid_until: string;
  message: string;
}

// ── Generic / Shared ─────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  total_pages: number;
  current_page: number;
  results: T[];
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details?: Record<string, string[]>;
  };
}

// ── Request DTOs ─────────────────────────────────────────────────────────────

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name?: string;
  language?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface UpdateProfileRequest {
  full_name?: string;
  username?: string;
  avatar?: string | null;
  language?: string;
  timezone?: string;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}

export interface ResetPasswordRequest {
  token: string;
  new_password: string;
}

export interface TelegramAuthData {
  id: number;
  first_name: string;
  last_name?: string;
  username?: string;
  photo_url?: string;
  auth_date: number;
  hash: string;
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
  ordering?: string;
  search?: string;
}

export interface ScanListParams extends PaginationParams {
  scan_type?: ScanType;
  status?: ScanStatus;
  date_from?: string;
  date_to?: string;
}
