import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Check, X } from 'lucide-react';
import toast from 'react-hot-toast';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { cn } from '@/utils/helpers';

interface PlanFeature {
  label: string;
  included: boolean;
  detail?: string;
}

interface PlanData {
  name: string;
  displayName: string;
  priceMonthly: number;
  priceYearly: number;
  description: string;
  popular?: boolean;
  features: PlanFeature[];
  cta: string;
}

const plans: PlanData[] = [
  {
    name: 'free',
    displayName: 'Free',
    priceMonthly: 0,
    priceYearly: 0,
    description: 'Get started with basic AI detection',
    features: [
      { label: '5 scans per day', included: true },
      { label: '10,000 words/month', included: true },
      { label: 'Sentence highlighting', included: true, detail: 'Basic' },
      { label: 'Humanizer', included: false },
      { label: 'File upload', included: false },
      { label: 'Word-level highlights', included: false },
      { label: 'PDF reports', included: false },
      { label: 'API access', included: false },
    ],
    cta: 'Current Plan',
  },
  {
    name: 'pro',
    displayName: 'Pro',
    priceMonthly: 12.99,
    priceYearly: 9.99,
    description: 'For professionals who need more',
    popular: true,
    features: [
      { label: 'Unlimited scans', included: true },
      { label: '300,000 words/month', included: true },
      { label: 'Sentence highlighting', included: true, detail: 'Detailed' },
      { label: 'Humanizer', included: true, detail: '100K words/mo' },
      { label: 'File upload (PDF, DOCX)', included: true },
      { label: 'Word-level highlights', included: true },
      { label: 'PDF reports', included: true },
      { label: 'API access', included: true, detail: '1K req/day' },
    ],
    cta: 'Upgrade to Pro',
  },
  {
    name: 'team',
    displayName: 'Team',
    priceMonthly: 29.99,
    priceYearly: 24.99,
    description: 'For teams and agencies',
    features: [
      { label: 'Unlimited scans', included: true },
      { label: '1M words/month', included: true },
      { label: 'All detection features', included: true },
      { label: 'Humanizer', included: true, detail: '500K words/mo' },
      { label: 'Style Fingerprint', included: true },
      { label: '"Prove It\'s Mine" certificate', included: true },
      { label: '5 team seats', included: true },
      { label: 'API access', included: true, detail: '5K req/day' },
    ],
    cta: 'Upgrade to Team',
  },
  {
    name: 'enterprise',
    displayName: 'Enterprise',
    priceMonthly: 0,
    priceYearly: 0,
    description: 'Custom solutions for large orgs',
    features: [
      { label: 'Everything in Team', included: true },
      { label: 'Unlimited everything', included: true },
      { label: 'SSO (SAML)', included: true },
      { label: 'Dedicated support manager', included: true },
      { label: 'Custom SLA (99.99%)', included: true },
      { label: 'On-premise deployment', included: true },
      { label: 'LMS integration', included: true },
      { label: 'Custom API limits', included: true },
    ],
    cta: 'Contact Sales',
  },
];

export default function Pricing() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [isYearly, setIsYearly] = useState(false);
  const [subscribingPlan, setSubscribingPlan] = useState<string | null>(null);

  const handleSelectPlan = async (plan: PlanData) => {
    if (plan.name === 'free') return;
    if (plan.name === 'enterprise') {
      window.location.href = 'mailto:sales@detex.ai?subject=Enterprise%20Plan%20Inquiry';
      return;
    }

    const token = localStorage.getItem('detex_access_token');
    if (!token) {
      toast.error('Please log in to upgrade your plan');
      navigate('/login');
      return;
    }

    setSubscribingPlan(plan.name);
    try {
      const response = await fetch('/api/v1/billing/subscribe/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          plan: plan.name,
          billing_period: isYearly ? 'yearly' : 'monthly',
        }),
      });

      const data = await response.json();
      if (response.ok) {
        if (data.checkout_url) {
          window.location.href = data.checkout_url;
        } else {
          toast.success(data.message || 'Subscription updated successfully');
        }
      } else {
        toast.error(data?.error?.message || 'Failed to process subscription');
      }
    } catch {
      toast.error('Network error. Please try again.');
    } finally {
      setSubscribingPlan(null);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-text-primary sm:text-4xl">
          {t('pricing.title')}
        </h1>
        <p className="mt-3 text-lg text-text-secondary">
          {t('pricing.subtitle')}
        </p>

        {/* Billing Toggle */}
        <div className="mt-8 inline-flex items-center gap-3 rounded-full border border-[var(--color-border)] bg-[var(--color-border-light,#F1F5F9)] p-1">
          <button
            onClick={() => setIsYearly(false)}
            className={cn(
              'rounded-full px-4 py-2 text-sm font-medium transition-colors',
              !isYearly ? 'bg-[var(--color-surface)] text-[var(--color-text-primary)] shadow-sm' : 'text-[var(--color-text-muted)]',
            )}
          >
            {t('pricing.monthly')}
          </button>
          <button
            onClick={() => setIsYearly(true)}
            className={cn(
              'rounded-full px-4 py-2 text-sm font-medium transition-colors',
              isYearly ? 'bg-[var(--color-surface)] text-[var(--color-text-primary)] shadow-sm' : 'text-[var(--color-text-muted)]',
            )}
          >
            {t('pricing.yearly')}
            <Badge variant="success" className="ml-2">
              {t('pricing.save')} 23%
            </Badge>
          </button>
        </div>
      </div>

      {/* Plans Grid */}
      <div className="mt-12 grid gap-6 lg:grid-cols-4">
        {plans.map((plan) => {
          const price = isYearly ? plan.priceYearly : plan.priceMonthly;
          const isEnterprise = plan.name === 'enterprise';

          return (
            <div
              key={plan.name}
              className={cn(
                'relative rounded-2xl border bg-surface p-6',
                plan.popular
                  ? 'border-primary-500 shadow-lg shadow-primary-500/10'
                  : 'border-border',
              )}
            >
              {plan.popular && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                  <Badge variant="info">{t('pricing.popular')}</Badge>
                </div>
              )}

              <h3 className="text-lg font-semibold text-text-primary">
                {plan.displayName}
              </h3>
              <p className="mt-1 text-sm text-text-muted">{plan.description}</p>

              <div className="mt-4">
                {isEnterprise ? (
                  <span className="text-3xl font-bold text-text-primary">Custom</span>
                ) : price === 0 ? (
                  <span className="text-3xl font-bold text-text-primary">$0</span>
                ) : (
                  <>
                    <span className="text-3xl font-bold text-text-primary">
                      ${price}
                    </span>
                    <span className="text-sm text-text-muted">
                      {isYearly ? t('pricing.perYear') : t('pricing.perMonth')}
                    </span>
                  </>
                )}
              </div>

              <Button
                className="mt-6"
                fullWidth
                variant={plan.popular ? 'primary' : 'outline'}
                onClick={() => handleSelectPlan(plan)}
                isLoading={subscribingPlan === plan.name}
                disabled={plan.name === 'free'}
              >
                {plan.cta}
              </Button>

              <ul className="mt-6 space-y-3">
                {plan.features.map((feature) => (
                  <li key={feature.label} className="flex items-start gap-2 text-sm">
                    {feature.included ? (
                      <Check size={16} className="mt-0.5 shrink-0 text-green-500" />
                    ) : (
                      <X size={16} className="mt-0.5 shrink-0 text-gray-300" />
                    )}
                    <span className={feature.included ? 'text-text-primary' : 'text-text-muted'}>
                      {feature.label}
                      {feature.detail && (
                        <span className="ml-1 text-xs text-text-muted">({feature.detail})</span>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </div>
  );
}
