import { Moon, Sun, Monitor } from 'lucide-react';
import { useEffect, useState } from 'react';
import { cn } from '@/utils/helpers';

type Theme = 'light' | 'dark' | 'system';

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(() => {
    if (typeof window === 'undefined') return 'light';
    return (localStorage.getItem('detex_theme') as Theme) || 'light';
  });

  useEffect(() => {
    const root = document.documentElement;

    if (theme === 'dark') {
      root.classList.add('dark');
      root.classList.remove('light');
    } else if (theme === 'light') {
      root.classList.add('light');
      root.classList.remove('dark');
    } else {
      root.classList.remove('light', 'dark');
    }

    localStorage.setItem('detex_theme', theme);
  }, [theme]);

  const cycleTheme = () => {
    setTheme((prev) => {
      if (prev === 'light') return 'dark';
      if (prev === 'dark') return 'system';
      return 'light';
    });
  };

  const icon =
    theme === 'dark' ? <Moon size={18} /> :
    theme === 'light' ? <Sun size={18} /> :
    <Monitor size={18} />;

  const label =
    theme === 'dark' ? 'Dark mode' :
    theme === 'light' ? 'Light mode' :
    'System theme';

  return (
    <button
      onClick={cycleTheme}
      className={cn(
        'flex items-center justify-center rounded-lg p-2 transition-colors',
        'text-text-muted hover:text-text-primary hover:bg-[var(--color-hover)]',
      )}
      aria-label={`Current: ${label}. Click to switch.`}
      title={label}
    >
      {icon}
    </button>
  );
}
