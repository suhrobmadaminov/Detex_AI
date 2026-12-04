import { useState, useEffect } from 'react';
import { useSearchParams, Link, useNavigate } from 'react-router-dom';
import { ScanSearch, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { ROUTES } from '@/utils/constants';

type VerifyState = 'loading' | 'success' | 'error' | 'expired';

export default function VerifyEmail() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get('token');
  const uid = searchParams.get('uid');

  const [state, setState] = useState<VerifyState>('loading');
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    if (!token || !uid) {
      setState('error');
      setErrorMessage('Invalid verification link. Please check your email and try again.');
      return;
    }

    const verifyEmail = async () => {
      try {
        const response = await fetch('/api/v1/auth/email/verify/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ token, uid }),
        });

        if (response.ok) {
          setState('success');
        } else {
          const data = await response.json();
          if (data.error?.code === 'TOKEN_EXPIRED') {
            setState('expired');
          } else {
            setState('error');
            setErrorMessage(data.error?.message || 'Failed to verify email.');
          }
        }
      } catch {
        setState('error');
        setErrorMessage('An unexpected error occurred. Please try again later.');
      }
    };

    verifyEmail();
  }, [token, uid]);

  const handleResend = async () => {
    setState('loading');
    try {
      const response = await fetch('/api/v1/auth/email/resend/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ uid }),
      });

      if (response.ok) {
        setState('success');
        setErrorMessage('');
      } else {
        setState('error');
        setErrorMessage('Failed to resend verification email. Please try again.');
      }
    } catch {
      setState('error');
      setErrorMessage('An unexpected error occurred.');
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="rounded-2xl border border-border bg-surface p-8 text-center shadow-sm">
          <div className="mx-auto mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-primary-600">
            <ScanSearch size={22} className="text-white" />
          </div>

          {/* Loading */}
          {state === 'loading' && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center">
                <Loader2 size={32} className="animate-spin text-primary-600" />
              </div>
              <h1 className="text-xl font-bold text-text-primary">Verifying Your Email</h1>
              <p className="mt-2 text-sm text-text-muted">Please wait while we verify your email address...</p>
            </>
          )}

          {/* Success */}
          {state === 'success' && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
                <CheckCircle size={24} className="text-green-600" />
              </div>
              <h1 className="text-xl font-bold text-text-primary">Email Verified!</h1>
              <p className="mt-2 text-sm text-text-muted">
                Your email has been verified successfully. You can now access all features of your account.
              </p>
              <Button className="mt-6" fullWidth onClick={() => navigate(ROUTES.DASHBOARD)}>
                Go to Dashboard
              </Button>
              <p className="mt-3 text-sm text-text-muted">
                Or{' '}
                <Link to={ROUTES.LOGIN} className="text-primary-600 hover:underline">
                  sign in
                </Link>{' '}
                to your account.
              </p>
            </>
          )}

          {/* Error */}
          {state === 'error' && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-100 dark:bg-red-900/30">
                <AlertCircle size={24} className="text-red-600" />
              </div>
              <h1 className="text-xl font-bold text-text-primary">Verification Failed</h1>
              <p className="mt-2 text-sm text-text-muted">{errorMessage}</p>
              <div className="mt-6 space-y-3">
                <Link to={ROUTES.LOGIN}>
                  <Button fullWidth variant="outline">
                    Go to Sign In
                  </Button>
                </Link>
              </div>
            </>
          )}

          {/* Expired */}
          {state === 'expired' && (
            <>
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-yellow-100 dark:bg-yellow-900/30">
                <AlertCircle size={24} className="text-yellow-600" />
              </div>
              <h1 className="text-xl font-bold text-text-primary">Link Expired</h1>
              <p className="mt-2 text-sm text-text-muted">
                This verification link has expired. Click below to receive a new one.
              </p>
              <Button className="mt-6" fullWidth onClick={handleResend}>
                Resend Verification Email
              </Button>
              <p className="mt-3 text-sm text-text-muted">
                Or{' '}
                <Link to={ROUTES.LOGIN} className="text-primary-600 hover:underline">
                  sign in
                </Link>{' '}
                to your account.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
