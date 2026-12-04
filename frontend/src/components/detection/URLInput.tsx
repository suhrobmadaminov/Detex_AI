import { useState } from 'react';

import { Input } from '@/components/common/Input';
import { Button } from '@/components/common/Button';
import { cn } from '@/utils/helpers';

interface URLInputProps {
  onSubmit: (url: string) => void;
  isLoading?: boolean;
  className?: string;
}

export function URLInput({ onSubmit, isLoading = false, className }: URLInputProps) {
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = () => {
    setError('');
    try {
      new URL(url);
      onSubmit(url);
    } catch {
      setError('Please enter a valid URL');
    }
  };

  return (
    <div className={cn('space-y-4', className)}>
      <div className="flex gap-3">
        <div className="flex-1">
          <Input
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              setError('');
            }}
            placeholder="https://example.com/article"
            error={error}
          />
        </div>
        <Button
          onClick={handleSubmit}
          isLoading={isLoading}
          disabled={!url.trim()}
          className="shrink-0"
        >
          Fetch & Scan
        </Button>
      </div>
      <p className="text-xs text-text-muted">
        Enter a URL to fetch and scan the page content for AI-generated text.
      </p>
    </div>
  );
}
