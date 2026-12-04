import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ScanSearch, Sparkles, Shield, ArrowRight } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { ROUTES } from '@/utils/constants';

export default function Home() {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-surface px-4 pb-20 pt-16 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl text-center">
          {/* Badge */}
          <div className="mb-6 inline-flex items-center gap-2 rounded-full bg-primary-50 px-4 py-1.5 text-sm font-medium text-primary-700">
            <Sparkles size={14} />
            {t('home.badge')}
          </div>

          {/* Title */}
          <h1 className="mx-auto max-w-4xl text-4xl font-extrabold tracking-tight text-text-primary sm:text-5xl lg:text-6xl">
            {t('home.title')}{' '}
            <span className="bg-gradient-to-r from-primary-600 to-primary-400 bg-clip-text text-transparent">
              {t('home.titleHighlight')}
            </span>
          </h1>

          {/* Subtitle */}
          <p className="mx-auto mt-6 max-w-2xl text-lg text-text-secondary">
            {t('home.subtitle')}
          </p>

          {/* CTA Buttons */}
          <div className="mt-10 flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
            <Link to={ROUTES.SCAN}>
              <Button size="lg" rightIcon={<ArrowRight size={18} />}>
                {t('home.cta')}
              </Button>
            </Link>
            <Link to={ROUTES.PRICING}>
              <Button variant="outline" size="lg">
                {t('nav.pricing')}
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="border-t border-border bg-background px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <h2 className="text-center text-3xl font-bold text-text-primary">
            {t('home.howTitle')}
          </h2>

          <div className="mt-16 grid gap-8 md:grid-cols-3">
            {[
              {
                icon: ScanSearch,
                title: t('home.step1Title'),
                desc: t('home.step1Desc'),
                step: '1',
              },
              {
                icon: Shield,
                title: t('home.step2Title'),
                desc: t('home.step2Desc'),
                step: '2',
              },
              {
                icon: Sparkles,
                title: t('home.step3Title'),
                desc: t('home.step3Desc'),
                step: '3',
              },
            ].map((item) => (
              <div
                key={item.step}
                className="rounded-xl border border-border bg-surface p-6 transition-shadow hover:shadow-md"
              >
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-primary-100 text-primary-600">
                  <item.icon size={24} />
                </div>
                <div className="mb-1 text-sm font-semibold text-primary-600">
                  Step {item.step}
                </div>
                <h3 className="mb-2 text-lg font-semibold text-text-primary">
                  {item.title}
                </h3>
                <p className="text-sm text-text-secondary">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="border-t border-border bg-surface px-4 py-16 sm:px-6 lg:px-8">
        <div className="mx-auto grid max-w-4xl grid-cols-2 gap-8 text-center md:grid-cols-4">
          {[
            { value: '99%+', label: 'Detection Accuracy' },
            { value: '5', label: 'Detection Layers' },
            { value: '3', label: 'Languages' },
            { value: '<3s', label: 'Processing Time' },
          ].map((stat) => (
            <div key={stat.label}>
              <div className="text-3xl font-bold text-primary-600">{stat.value}</div>
              <div className="mt-1 text-sm text-text-muted">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Section */}
      <section className="border-t border-border bg-primary-600 px-4 py-16 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <h2 className="text-3xl font-bold text-white">
            {t('home.readyTitle')}
          </h2>
          <p className="mt-4 text-lg text-primary-100">
            {t('home.readyDesc')}
          </p>
          <Link to={ROUTES.REGISTER} className="mt-8 inline-block">
            <Button
              size="lg"
              variant="secondary"
              rightIcon={<ArrowRight size={18} />}
            >
              {t('home.cta')}
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}
