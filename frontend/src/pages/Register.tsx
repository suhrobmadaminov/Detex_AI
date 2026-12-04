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

const registerSchema = z
  .object({
    email: z.string().email('Please enter a valid email'),
    full_name: z.string().min(2, 'Name must be at least 2 characters').optional().or(z.literal('')),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .regex(/[A-Z]/, 'Must include an uppercase letter')
      .regex(/[a-z]/, 'Must include a lowercase letter')
      .regex(/\d/, 'Must include a number'),
    password_confirm: z.string(),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match',
    path: ['password_confirm'],
  });

type RegisterForm = z.infer<typeof registerSchema>;

export default function Register() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterForm) => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/auth/register/', {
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
        const message = result?.error?.message || result?.detail || 'Registration failed';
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
          <div className="mb-6 text-center">
            <div className="mx-auto mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-primary-600">
              <ScanSearch size={22} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-text-primary">{t('auth.signUpTitle')}</h1>
            <p className="mt-1 text-sm text-text-muted">{t('auth.signUpSubtitle')}</p>
          </div>

          <div className="space-y-3">
            <Button variant="outline" fullWidth>{t('auth.continueGoogle')}</Button>
            <Button variant="outline" fullWidth>{t('auth.continueTelegram')}</Button>
          </div>

          <div className="my-6 flex items-center gap-3">
            <div className="h-px flex-1 bg-border" />
            <span className="text-xs text-text-muted">{t('auth.or')}</span>
            <div className="h-px flex-1 bg-border" />
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label={t('auth.fullName')}
              placeholder="John Doe"
              error={errors.full_name?.message}
              {...register('full_name')}
            />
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
                placeholder="Min. 8 characters"
                error={errors.password?.message}
                {...register('password')}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-8 text-text-muted"
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            <Input
              label={t('auth.confirmPassword')}
              type="password"
              placeholder="Repeat password"
              error={errors.password_confirm?.message}
              {...register('password_confirm')}
            />

            <Button type="submit" fullWidth isLoading={isLoading}>
              {t('auth.signUp')}
            </Button>
          </form>

          <p className="mt-6 text-center text-sm text-text-muted">
            {t('auth.hasAccount')}{' '}
            <Link to={ROUTES.LOGIN} className="font-medium text-primary-600 hover:underline">
              {t('auth.signIn')}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
