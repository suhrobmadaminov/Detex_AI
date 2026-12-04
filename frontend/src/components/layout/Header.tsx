import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Menu, X, ScanSearch, BarChart3, Sparkles, User } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { ThemeToggle } from '@/components/common/ThemeToggle';
import { LanguageSwitcher } from '@/components/common/LanguageSwitcher';
import { cn } from '@/utils/helpers';
import { ROUTES } from '@/utils/constants';

export function Header() {
  const { t } = useTranslation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const isAuthenticated = false;

  const navLinks = [
    { to: ROUTES.SCAN, label: t('nav.scanner'), icon: ScanSearch },
    { to: '/humanize', label: t('nav.humanizer'), icon: Sparkles },
    { to: ROUTES.PRICING, label: t('nav.pricing'), icon: BarChart3 },
  ];

  const isActive = (path: string) => location.pathname === path;

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--color-border)] bg-[var(--color-surface)]/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2.5 transition-opacity hover:opacity-80">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-primary-700 shadow-sm shadow-primary-500/25">
            <ScanSearch size={18} className="text-white" />
          </div>
          <span className="text-xl font-bold text-[var(--color-text-primary)]">
            Detex
          </span>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-1 md:flex">
          {navLinks.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className={cn(
                'flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                isActive(link.to)
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-hover)] hover:text-[var(--color-text-primary)]',
              )}
            >
              <link.icon size={16} />
              {link.label}
            </Link>
          ))}
        </nav>

        {/* Desktop Actions */}
        <div className="hidden items-center gap-2 md:flex">
          <LanguageSwitcher />
          <ThemeToggle />

          {isAuthenticated ? (
            <>
              <Link to={ROUTES.DASHBOARD}>
                <Button variant="ghost" size="sm">{t('nav.dashboard')}</Button>
              </Link>
              <button
                type="button"
                title="Account"
                className="flex h-9 w-9 items-center justify-center rounded-full bg-primary-100 text-primary-700 transition-colors hover:bg-primary-200"
              >
                <User size={18} />
              </button>
            </>
          ) : (
            <>
              <Link to={ROUTES.LOGIN}>
                <Button variant="ghost" size="sm">{t('nav.login')}</Button>
              </Link>
              <Link to={ROUTES.REGISTER}>
                <Button size="sm">{t('nav.signup')}</Button>
              </Link>
            </>
          )}
        </div>

        {/* Mobile */}
        <div className="flex items-center gap-1 md:hidden">
          <ThemeToggle />
          <button
            className="rounded-lg p-2 text-[var(--color-text-secondary)] hover:bg-[var(--color-hover)]"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="border-t border-[var(--color-border)] bg-[var(--color-surface)] px-4 py-4 md:hidden">
          <nav className="space-y-1">
            {navLinks.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  isActive(link.to)
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-hover)]',
                )}
                onClick={() => setMobileMenuOpen(false)}
              >
                <link.icon size={18} />
                {link.label}
              </Link>
            ))}
          </nav>
          <div className="mt-4 space-y-2 border-t border-[var(--color-border)] pt-4">
            {isAuthenticated ? (
              <Button variant="outline" fullWidth onClick={() => { navigate(ROUTES.DASHBOARD); setMobileMenuOpen(false); }}>
                {t('nav.dashboard')}
              </Button>
            ) : (
              <>
                <Button variant="outline" fullWidth onClick={() => { navigate(ROUTES.LOGIN); setMobileMenuOpen(false); }}>
                  {t('nav.login')}
                </Button>
                <Button fullWidth onClick={() => { navigate(ROUTES.REGISTER); setMobileMenuOpen(false); }}>
                  {t('nav.signup')}
                </Button>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
