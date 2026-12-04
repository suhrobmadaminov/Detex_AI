export const API_BASE_URL = import.meta.env.VITE_API_URL || '';
export const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8001';

export const SUPPORTED_LANGUAGES = [
  { code: 'en', name: 'English', flag: '🇺🇸' },
  { code: 'ru', name: 'Русский', flag: '🇷🇺' },
  { code: 'uz', name: "O'zbekcha", flag: '🇺🇿' },
] as const;

export const MAX_FILE_SIZES = {
  text: 50 * 1024 * 1024,    // 50MB
  image: 50 * 1024 * 1024,   // 50MB
  audio: 200 * 1024 * 1024,  // 200MB
  video: 500 * 1024 * 1024,  // 500MB
  avatar: 5 * 1024 * 1024,   // 5MB
} as const;

export const ROUTES = {
  HOME: '/',
  SCAN: '/scan',
  HUMANIZE: '/humanize',
  MEDIA: '/media',
  PLAGIARISM: '/plagiarism',
  OPTIMIZER: '/optimizer',
  DASHBOARD: '/dashboard',
  SETTINGS: '/settings',
  PRICING: '/pricing',
  LOGIN: '/login',
  REGISTER: '/register',
  FORGOT_PASSWORD: '/forgot-password',
  API_KEYS: '/api-keys',
} as const;

export const CLASSIFICATION_LABELS: Record<string, string> = {
  human: 'Human',
  ai: 'AI Detected',
  mixed: 'Mixed Content',
  ai_paraphrased: 'AI-Paraphrased',
};

export const MIN_WORDS_FOR_SCAN = 50;
export const MAX_WORDS_FOR_SCAN = 100000;
