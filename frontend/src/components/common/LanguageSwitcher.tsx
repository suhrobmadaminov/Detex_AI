import { useTranslation } from 'react-i18next';
import { useState, useRef, useEffect } from 'react';
import { cn } from '@/utils/helpers';

/** Inline SVG flags that work on all platforms (Windows doesn't render emoji flags). */
function USFlag({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 640 480" xmlns="http://www.w3.org/2000/svg">
      <rect width="640" height="480" fill="#bd3d44" />
      <rect y="37" width="640" height="37" fill="#fff" />
      <rect y="111" width="640" height="37" fill="#fff" />
      <rect y="185" width="640" height="37" fill="#fff" />
      <rect y="259" width="640" height="37" fill="#fff" />
      <rect y="333" width="640" height="37" fill="#fff" />
      <rect y="407" width="640" height="37" fill="#fff" />
      <rect width="260" height="259" fill="#192f5d" />
    </svg>
  );
}

function RUFlag({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 640 480" xmlns="http://www.w3.org/2000/svg">
      <rect width="640" height="160" fill="#fff" />
      <rect y="160" width="640" height="160" fill="#0039a6" />
      <rect y="320" width="640" height="160" fill="#d52b1e" />
    </svg>
  );
}

function UZFlag({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 640 480" xmlns="http://www.w3.org/2000/svg">
      <rect width="640" height="160" fill="#1eb53a" />
      <rect y="160" width="640" height="26" fill="#ce1126" />
      <rect y="186" width="640" height="8" fill="#fff" />
      <rect y="194" width="640" height="92" fill="#fff" />
      <rect y="286" width="640" height="8" fill="#fff" />
      <rect y="294" width="640" height="26" fill="#ce1126" />
      <rect y="320" width="640" height="160" fill="#0099b5" />
      <circle cx="140" cy="80" r="40" fill="#fff" />
      <circle cx="152" cy="80" r="34" fill="#1eb53a" />
    </svg>
  );
}

const FLAG_COMPONENTS: Record<string, React.FC<{ className?: string }>> = {
  en: USFlag,
  ru: RUFlag,
  uz: UZFlag,
};

const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'ru', label: 'Русский' },
  { code: 'uz', label: "O'zbekcha" },
] as const;

export function LanguageSwitcher() {
  const { i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  const currentLang = LANGUAGES.find((l) => l.code === i18n.language) || LANGUAGES[0];
  const CurrentFlag = FLAG_COMPONENTS[currentLang.code] || USFlag;

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className={cn(
          'flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-sm transition-colors',
          'text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-hover)]',
        )}
        aria-label="Change language"
      >
        <CurrentFlag className="h-4 w-6 rounded-sm object-cover shadow-sm" />
        <span className="hidden text-xs font-medium sm:inline">
          {currentLang.code.toUpperCase()}
        </span>
      </button>

      {open && (
        <div className="absolute right-0 top-full z-50 mt-1.5 min-w-[170px] overflow-hidden rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] py-1 shadow-xl">
          {LANGUAGES.map((lang) => {
            const FlagComp = FLAG_COMPONENTS[lang.code] || USFlag;
            return (
              <button
                key={lang.code}
                type="button"
                onClick={() => {
                  i18n.changeLanguage(lang.code);
                  setOpen(false);
                }}
                className={cn(
                  'flex w-full items-center gap-3 px-3 py-2.5 text-sm transition-colors',
                  lang.code === i18n.language
                    ? 'bg-primary-50 text-primary-700 font-medium'
                    : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-hover)]',
                )}
              >
                <FlagComp className="h-4 w-6 rounded-sm shadow-sm" />
                <span>{lang.label}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
