import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuthStore } from '@/store/useAuthStore';
import type {
  LoginRequest,
  RegisterRequest,
  AuthResponse,
} from '@/api/types';

const api = axios.create({ baseURL: '/api/v1' });

export function useAuth() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { setAuth, logout: clearAuth, isAuthenticated, user } = useAuthStore();

  const loginMutation = useMutation({
    mutationFn: async (data: LoginRequest): Promise<AuthResponse> => {
      const res = await api.post<AuthResponse>('/auth/login/', data);
      return res.data;
    },
    onSuccess: (data) => {
      setAuth(data.user, data.tokens);
      queryClient.invalidateQueries({ queryKey: ['user'] });
    },
  });

  const registerMutation = useMutation({
    mutationFn: async (data: RegisterRequest): Promise<AuthResponse> => {
      const res = await api.post<AuthResponse>('/auth/register/', data);
      return res.data;
    },
    onSuccess: (data) => {
      setAuth(data.user, data.tokens);
      queryClient.invalidateQueries({ queryKey: ['user'] });
    },
  });

  const login = (email: string, password: string) => {
    return loginMutation.mutateAsync({ email, password });
  };

  const register = (data: RegisterRequest) => {
    return registerMutation.mutateAsync(data);
  };

  const logout = () => {
    clearAuth();
    queryClient.clear();
    navigate('/login');
  };

  return {
    login,
    register,
    logout,
    user,
    isAuthenticated,
    isLoggingIn: loginMutation.isPending,
    isRegistering: registerMutation.isPending,
    loginError: loginMutation.error,
    registerError: registerMutation.error,
  };
}
