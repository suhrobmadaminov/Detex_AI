import axios, { AxiosInstance, InternalAxiosRequestConfig } from 'axios';

const tgApiClient: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
  timeout: 30_000,
});

// Request interceptor: attach Telegram initData for authentication
tgApiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const tg = window.Telegram?.WebApp;
    if (tg?.initData && config.headers) {
      config.headers['X-Telegram-InitData'] = tg.initData;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

// Response interceptor: normalize errors
tgApiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const formatted = error.response?.data ?? {
      error: {
        code: 'NETWORK_ERROR',
        message: error.message || 'An unexpected network error occurred',
      },
    };
    return Promise.reject(formatted);
  },
);

export default tgApiClient;
