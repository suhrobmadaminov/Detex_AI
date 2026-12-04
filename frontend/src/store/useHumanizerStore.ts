import { create } from 'zustand';

interface HumanizerSettings {
  readability: 'simple' | 'moderate' | 'advanced';
  purpose: 'general' | 'academic' | 'creative' | 'business';
  intensity: 'light' | 'medium' | 'aggressive';
  language: string;
  useStyleFingerprint: boolean;
}

interface HumanizerState {
  originalText: string;
  humanizedText: string;
  settings: HumanizerSettings;
  isHumanizing: boolean;
}

interface HumanizerActions {
  setOriginalText: (text: string) => void;
  setHumanizedText: (text: string) => void;
  setSettings: (settings: Partial<HumanizerSettings>) => void;
  clear: () => void;
}

const defaultSettings: HumanizerSettings = {
  readability: 'moderate',
  purpose: 'general',
  intensity: 'medium',
  language: 'en',
  useStyleFingerprint: false,
};

export const useHumanizerStore = create<HumanizerState & HumanizerActions>()((set, get) => ({
  originalText: '',
  humanizedText: '',
  settings: { ...defaultSettings },
  isHumanizing: false,

  setOriginalText: (text) => {
    set({ originalText: text });
  },

  setHumanizedText: (text) => {
    set({ humanizedText: text, isHumanizing: false });
  },

  setSettings: (partial) => {
    const { settings } = get();
    set({ settings: { ...settings, ...partial } });
  },

  clear: () => {
    set({
      originalText: '',
      humanizedText: '',
      isHumanizing: false,
      settings: { ...defaultSettings },
    });
  },
}));
