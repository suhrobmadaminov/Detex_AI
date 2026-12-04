import toast, { Toaster as HotToaster, type ToastOptions } from 'react-hot-toast';

export { toast };

export function Toaster() {
  return (
    <HotToaster
      position="top-right"
      gutter={8}
      toastOptions={{
        duration: 4000,
        style: {
          background: 'var(--color-surface)',
          color: 'var(--color-text-primary)',
          border: '1px solid var(--color-border)',
          borderRadius: '0.75rem',
          padding: '0.75rem 1rem',
          fontSize: '0.875rem',
          boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
        },
        success: {
          iconTheme: {
            primary: 'var(--color-human)',
            secondary: '#fff',
          },
        },
        error: {
          iconTheme: {
            primary: 'var(--color-ai)',
            secondary: '#fff',
          },
        },
      }}
    />
  );
}

export function showToast(message: string, type: 'success' | 'error' | 'info' = 'info', options?: ToastOptions) {
  switch (type) {
    case 'success':
      return toast.success(message, options);
    case 'error':
      return toast.error(message, options);
    default:
      return toast(message, options);
  }
}
