import { create } from 'zustand';
import type { User, AuthTokens } from '@/api/types';

const TOKENS_KEY = 'detex_auth_tokens';

interface AuthState {
  user: User | null;
  tokens: AuthTokens | null;
  isAuthenticated: boolean;
}

interface AuthActions {
  setAuth: (user: User, tokens: AuthTokens) => void;
  logout: () => void;
  updateUser: (partial: Partial<User>) => void;
  loadFromStorage: () => void;
}

function loadInitialTokens(): Pick<AuthState, 'tokens' | 'isAuthenticated'> {
  try {
    const stored = localStorage.getItem(TOKENS_KEY);
    if (stored) {
      const tokens = JSON.parse(stored) as AuthTokens;
      return { tokens, isAuthenticated: true };
    }
  } catch {
    localStorage.removeItem(TOKENS_KEY);
  }
  return { tokens: null, isAuthenticated: false };
}

const initialTokenState = loadInitialTokens();

export const useAuthStore = create<AuthState & AuthActions>()((set, get) => ({
  user: null,
  tokens: initialTokenState.tokens,
  isAuthenticated: initialTokenState.isAuthenticated,

  setAuth: (user, tokens) => {
    localStorage.setItem(TOKENS_KEY, JSON.stringify(tokens));
    set({ user, tokens, isAuthenticated: true });
  },

  logout: () => {
    localStorage.removeItem(TOKENS_KEY);
    set({ user: null, tokens: null, isAuthenticated: false });
  },

  updateUser: (partial) => {
    const { user } = get();
    if (user) {
      set({ user: { ...user, ...partial } });
    }
  },

  loadFromStorage: () => {
    try {
      const stored = localStorage.getItem(TOKENS_KEY);
      if (stored) {
        const tokens = JSON.parse(stored) as AuthTokens;
        set({ tokens, isAuthenticated: true });
      }
    } catch {
      localStorage.removeItem(TOKENS_KEY);
    }
  },
}));
