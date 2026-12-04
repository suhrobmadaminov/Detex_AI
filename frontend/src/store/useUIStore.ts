import { create } from 'zustand';
import { persist } from 'zustand/middleware';

type Theme = 'light' | 'dark' | 'system';
type Language = 'en' | 'ru' | 'uz';

interface UIState {
  theme: Theme;
  language: Language;
  sidebarOpen: boolean;
}

interface UIActions {
  setTheme: (theme: Theme) => void;
  setLanguage: (lang: Language) => void;
  toggleSidebar: () => void;
}

export const useUIStore = create<UIState & UIActions>()(
  persist(
    (set) => ({
      theme: 'system',
      language: 'en',
      sidebarOpen: false,

      setTheme: (theme) => {
        set({ theme });
      },

      setLanguage: (lang) => {
        set({ language: lang });
      },

      toggleSidebar: () => {
        set((state) => ({ sidebarOpen: !state.sidebarOpen }));
      },
    }),
    {
      name: 'detex-ui-settings',
      partialize: (state) => ({
        theme: state.theme,
        language: state.language,
      }),
    },
  ),
);
