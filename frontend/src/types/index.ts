// Re-export all API types
export type {
  User,
  AuthTokens,
  AuthResponse,
  ScanType,
  ScanStatus,
  Classification,
  Scan,
  SentenceScore,
  WordHighlight,
  LayerDetail,
  ScanResult,
  Plan,
  SubscriptionStatus,
  BillingPeriod,
  Subscription,
  Usage,
  Invoice,
  SubscribeResponse,
  PromoResponse,
  PaginatedResponse,
  ApiError,
  RegisterRequest,
  LoginRequest,
  UpdateProfileRequest,
  ChangePasswordRequest,
  ResetPasswordRequest,
  TelegramAuthData,
  PaginationParams,
  ScanListParams,
} from '@/api/types';

// ── UI-specific types ────────────────────────────────────────────────────────

export type Theme = 'light' | 'dark' | 'system';

export type Language = 'en' | 'ru' | 'uz';

export interface TabItem {
  key: string;
  label: string;
  icon?: React.ReactNode;
  disabled?: boolean;
}

export interface NavLink {
  to: string;
  label: string;
  icon?: React.ElementType;
  badge?: string | number;
}

export type ToastType = 'success' | 'error' | 'info' | 'warning';
