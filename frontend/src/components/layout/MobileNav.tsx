import { Link, useLocation } from 'react-router-dom';
import { ScanSearch, Sparkles, LayoutDashboard, Menu } from 'lucide-react';
import { cn } from '@/utils/helpers';
import { ROUTES } from '@/utils/constants';
import { useState } from 'react';

interface MobileTab {
  to: string;
  label: string;
  icon: React.ElementType;
}

const tabs: MobileTab[] = [
  { to: ROUTES.SCAN, label: 'Scanner', icon: ScanSearch },
  { to: ROUTES.HUMANIZE, label: 'Humanizer', icon: Sparkles },
  { to: ROUTES.DASHBOARD, label: 'Dashboard', icon: LayoutDashboard },
];

const menuLinks = [
  { to: ROUTES.MEDIA, label: 'Media Analysis' },
  { to: ROUTES.PLAGIARISM, label: 'Plagiarism Check' },
  { to: ROUTES.OPTIMIZER, label: 'Optimizer' },
  { to: ROUTES.SETTINGS, label: 'Settings' },
  { to: ROUTES.PRICING, label: 'Pricing' },
  { to: ROUTES.API_KEYS, label: 'API Keys' },
];

export function MobileNav() {
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <>
      {/* Menu overlay */}
      {menuOpen && (
        <div className="fixed inset-0 z-40 bg-black/50 md:hidden" onClick={() => setMenuOpen(false)}>
          <div
            className="absolute bottom-16 left-0 right-0 rounded-t-2xl border-t border-border bg-surface p-4"
            onClick={(e) => e.stopPropagation()}
          >
            <nav className="space-y-1">
              {menuLinks.map((link) => (
                <Link
                  key={link.to}
                  to={link.to}
                  className="block rounded-lg px-4 py-3 text-sm font-medium text-text-secondary hover:bg-gray-100 dark:hover:bg-gray-800"
                  onClick={() => setMenuOpen(false)}
                >
                  {link.label}
                </Link>
              ))}
            </nav>
          </div>
        </div>
      )}

      {/* Bottom tab bar */}
      <nav className="fixed bottom-0 left-0 right-0 z-50 border-t border-border bg-surface md:hidden">
        <div className="flex items-center justify-around">
          {tabs.map((tab) => {
            const isActive = location.pathname.startsWith(tab.to);
            return (
              <Link
                key={tab.to}
                to={tab.to}
                className={cn(
                  'flex flex-1 flex-col items-center gap-1 py-2 text-xs font-medium transition-colors',
                  isActive
                    ? 'text-primary-600'
                    : 'text-text-muted hover:text-text-secondary',
                )}
              >
                <tab.icon size={20} />
                <span>{tab.label}</span>
              </Link>
            );
          })}
          <button
            onClick={() => setMenuOpen(!menuOpen)}
            className={cn(
              'flex flex-1 flex-col items-center gap-1 py-2 text-xs font-medium transition-colors',
              menuOpen ? 'text-primary-600' : 'text-text-muted hover:text-text-secondary',
            )}
          >
            <Menu size={20} />
            <span>Menu</span>
          </button>
        </div>
      </nav>
    </>
  );
}
