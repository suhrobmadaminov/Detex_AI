import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ScanSearch } from 'lucide-react';

export function Footer() {
  const { t } = useTranslation();

  const links = {
    product: [
      { label: t('nav.scanner'), to: '/scan' },
      { label: t('nav.humanizer'), to: '/humanize' },
      { label: t('nav.pricing'), to: '/pricing' },
    ],
    resources: [
      { label: 'API Documentation', to: '/api/docs' },
      { label: 'Blog', to: '/blog' },
      { label: 'Help Center', to: '/help' },
    ],
    legal: [
      { label: t('footer.privacy'), to: '/privacy' },
      { label: t('footer.terms'), to: '/terms' },
    ],
  };

  return (
    <footer className="border-t border-[var(--color-border)] bg-[var(--color-surface)]">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 gap-8 md:grid-cols-4">
          {/* Brand */}
          <div className="col-span-2 md:col-span-1">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600">
                <ScanSearch size={18} className="text-white" />
              </div>
              <span className="text-lg font-bold text-text-primary">Detex</span>
            </div>
            <p className="mt-3 text-sm text-text-muted">
              {t('footer.tagline')}
            </p>
          </div>

          {/* Product */}
          <div>
            <h3 className="text-sm font-semibold text-text-primary">{t('footer.product')}</h3>
            <ul className="mt-3 space-y-2">
              {links.product.map((link) => (
                <li key={link.to}>
                  <Link to={link.to} className="text-sm text-text-muted hover:text-text-primary">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h3 className="text-sm font-semibold text-text-primary">{t('footer.resources')}</h3>
            <ul className="mt-3 space-y-2">
              {links.resources.map((link) => (
                <li key={link.to}>
                  <Link to={link.to} className="text-sm text-text-muted hover:text-text-primary">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Legal */}
          <div>
            <h3 className="text-sm font-semibold text-text-primary">{t('footer.legal')}</h3>
            <ul className="mt-3 space-y-2">
              {links.legal.map((link) => (
                <li key={link.to}>
                  <Link to={link.to} className="text-sm text-text-muted hover:text-text-primary">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-10 border-t border-border pt-6 text-center text-sm text-text-muted">
          {t('footer.copyright')}
        </div>
      </div>
    </footer>
  );
}
