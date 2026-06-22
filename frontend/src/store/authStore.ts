import { create } from 'zustand';
import { User, Token, authApi } from '../api/auth';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (tokenData: Token) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: localStorage.getItem('token'),
  isAuthenticated: !!localStorage.getItem('token'),

  login: async (tokenData: Token) => {
    localStorage.setItem('token', tokenData.access_token);
    localStorage.setItem('refresh_token', tokenData.refresh_token);
    set({ token: tokenData.access_token, isAuthenticated: true });
    await get().checkAuth();
  },

  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('refresh_token');
    set({ user: null, token: null, isAuthenticated: false });
  },

  checkAuth: async () => {
    const { token, logout } = get();
    if (!token) return;

    try {
      const user = await authApi.getMe(token);
      set({ user });
    } catch (error) {
      console.error('Failed to authenticate token', error);
      logout();
    }
  },
}));
