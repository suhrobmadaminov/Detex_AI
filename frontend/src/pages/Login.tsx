import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ScanSearch, Eye, EyeOff } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import toast from 'react-hot-toast';
import { Button } from '@/components/common/Button';
import { Input } from '@/components/common/Input';
import { ROUTES } from '@/utils/constants';

const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type LoginForm = z.infer<typeof loginSchema>;

export default function Login() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginForm) => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/auth/login/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });

      const result = await response.json();
      if (response.ok) {
        localStorage.setItem('detex_access_token', result.tokens.access);
        localStorage.setItem('detex_refresh_token', result.tokens.refresh);
        navigate(ROUTES.DASHBOARD);
      } else {
        const message = result?.error?.message || result?.detail || 'Invalid credentials';
        toast.error(message);
      }
    } catch {
      toast.error('Network error. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="rounded-2xl border border-border bg-surface p-8 shadow-sm">
          {/* Logo */}
          <div className="mb-6 text-center">
            <div className="mx-auto mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-primary-600">
              <ScanSearch size={22} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-text-primary">{t('auth.welcomeBack')}</h1>
            <p className="mt-1 text-sm text-text-muted">{t('auth.signInSubtitle')}</p>
          </div>

          {/* Social Login */}
          <div className="space-y-3">
            <Button variant="outline" fullWidth>
              {t('auth.continueGoogle')}
            </Button>
            <Button variant="outline" fullWidth>
              {t('auth.continueTelegram')}
            </Button>
          </div>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-border" />
            <span className="text-xs text-text-muted">{t('auth.or')}</span>
            <div className="h-px flex-1 bg-border" />
          </div>

          {/* Email/Password Form */}
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label={t('auth.email')}
              type="email"
              placeholder="you@example.com"
              error={errors.email?.message}
              {...register('email')}
            />

            <div className="relative">
              <Input
                label={t('auth.password')}
                type={showPassword ? 'text' : 'password'}
                placeholder="••••••••"
                error={errors.password?.message}
                {...register('password')}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-8 text-text-muted hover:text-text-primary"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            <div className="text-right">
              <Link to={ROUTES.FORGOT_PASSWORD} className="text-xs text-primary-600 hover:underline">
                {t('auth.forgotPassword')}
              </Link>
            </div>

            <Button type="submit" fullWidth isLoading={isLoading}>
              {t('auth.signIn')}
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-text-muted">
            {t('auth.noAccount')}{' '}
            <Link to={ROUTES.REGISTER} className="font-medium text-primary-600 hover:underline">
              {t('auth.signUp')}
            </Link>
          </p>

          <p className="mt-4 text-center text-xs text-text-muted">
            {t('auth.termsAgree')}
          </p>
        </div>
      </div>
    </div>
  );
}
