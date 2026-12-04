import apiClient, { tokenStore } from './client';
import type {
  AuthResponse,
  ChangePasswordRequest,
  LoginRequest,
  RegisterRequest,
  ResetPasswordRequest,
  TelegramAuthData,
  UpdateProfileRequest,
  User,
} from './types';

const AUTH = '/auth';

export async function register(data: RegisterRequest): Promise<AuthResponse> {
  const res = await apiClient.post<AuthResponse>(`${AUTH}/register/`, data);
  tokenStore.set(res.data.tokens);
  return res.data;
}

export async function login(data: LoginRequest): Promise<AuthResponse> {
  const res = await apiClient.post<AuthResponse>(`${AUTH}/login/`, data);
  tokenStore.set(res.data.tokens);
  return res.data;
}

export async function logout(refreshToken?: string): Promise<void> {
  const token = refreshToken ?? tokenStore.getRefresh();
  try {
    await apiClient.post(`${AUTH}/logout/`, { refresh: token });
  } finally {
    tokenStore.clear();
  }
}

export async function getMe(): Promise<User> {
  const res = await apiClient.get<User>(`${AUTH}/me/`);
  return res.data;
}

export async function updateProfile(
  data: UpdateProfileRequest,
): Promise<User> {
  const res = await apiClient.patch<User>(`${AUTH}/me/`, data);
  return res.data;
}

export async function changePassword(
  data: ChangePasswordRequest,
): Promise<void> {
  await apiClient.post(`${AUTH}/change-password/`, data);
}

export async function forgotPassword(email: string): Promise<void> {
  await apiClient.post(`${AUTH}/forgot-password/`, { email });
}

export async function resetPassword(
  data: ResetPasswordRequest,
): Promise<void> {
  await apiClient.post(`${AUTH}/reset-password/`, data);
}

export async function googleAuth(credential: string): Promise<AuthResponse> {
  const res = await apiClient.post<AuthResponse>(`${AUTH}/google/`, {
    credential,
  });
  tokenStore.set(res.data.tokens);
  return res.data;
}

export async function telegramAuth(
  data: TelegramAuthData,
): Promise<AuthResponse> {
  const res = await apiClient.post<AuthResponse>(`${AUTH}/telegram/`, data);
  tokenStore.set(res.data.tokens);
  return res.data;
}
