import { useCallback, useMemo } from 'react';

interface TelegramWebApp {
  ready: () => void;
  expand: () => void;
  close: () => void;
  initData: string;
  initDataUnsafe: Record<string, unknown>;
  MainButton: {
    text: string;
    color: string;
    textColor: string;
    isVisible: boolean;
    isProgressVisible: boolean;
    isActive: boolean;
    show: () => void;
    hide: () => void;
    enable: () => void;
    disable: () => void;
    showProgress: (leaveActive?: boolean) => void;
    hideProgress: () => void;
    setText: (text: string) => void;
    onClick: (callback: () => void) => void;
    offClick: (callback: () => void) => void;
    setParams: (params: Record<string, unknown>) => void;
  };
  BackButton: {
    isVisible: boolean;
    show: () => void;
    hide: () => void;
    onClick: (callback: () => void) => void;
    offClick: (callback: () => void) => void;
  };
  HapticFeedback: {
    impactOccurred: (style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft') => void;
    notificationOccurred: (type: 'error' | 'success' | 'warning') => void;
    selectionChanged: () => void;
  };
  themeParams: {
    bg_color?: string;
    text_color?: string;
    hint_color?: string;
    link_color?: string;
    button_color?: string;
    button_text_color?: string;
    secondary_bg_color?: string;
  };
  colorScheme: 'light' | 'dark';
  isExpanded: boolean;
  viewportHeight: number;
  viewportStableHeight: number;
}

declare global {
  interface Window {
    Telegram?: {
      WebApp: TelegramWebApp;
    };
  }
}

export function useTelegram() {
  const tg = window.Telegram?.WebApp;

  const mainButton = tg?.MainButton ?? null;
  const backButton = tg?.BackButton ?? null;
  const haptic = tg?.HapticFeedback ?? null;
  const themeParams = tg?.themeParams ?? null;
  const initData = tg?.initData ?? '';
  const colorScheme = tg?.colorScheme ?? 'light';

  const closeTelegram = useCallback(() => {
    tg?.close();
  }, [tg]);

  const showMainButton = useCallback(
    (text: string, onClick: () => void) => {
      if (!mainButton) return;
      mainButton.setText(text);
      mainButton.onClick(onClick);
      mainButton.show();
    },
    [mainButton],
  );

  const hideMainButton = useCallback(() => {
    mainButton?.hide();
  }, [mainButton]);

  return useMemo(
    () => ({
      tg: tg ?? null,
      mainButton,
      backButton,
      haptic,
      themeParams,
      initData,
      colorScheme,
      closeTelegram,
      showMainButton,
      hideMainButton,
    }),
    [tg, mainButton, backButton, haptic, themeParams, initData, colorScheme, closeTelegram, showMainButton, hideMainButton],
  );
}
