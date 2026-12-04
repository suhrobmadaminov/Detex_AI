import { Link } from 'react-router-dom';
import { Home, ArrowLeft } from 'lucide-react';
import { Button } from '@/components/common/Button';

export default function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 py-16 text-center">
      <div className="text-8xl font-bold text-primary-200">404</div>
      <h1 className="mt-4 text-2xl font-bold text-text-primary">Page Not Found</h1>
      <p className="mt-2 text-text-muted">
        The page you&apos;re looking for doesn&apos;t exist or has been moved.
      </p>
      <div className="mt-8 flex gap-3">
        <Link to="/">
          <Button leftIcon={<Home size={16} />}>Go Home</Button>
        </Link>
        <Button variant="outline" onClick={() => window.history.back()} leftIcon={<ArrowLeft size={16} />}>
          Go Back
        </Button>
      </div>
    </div>
  );
}
