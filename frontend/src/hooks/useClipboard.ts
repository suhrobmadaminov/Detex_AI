import { useCallback, useState } from 'react';
import toast from 'react-hot-toast';

export function useClipboard() {
  const [copied, setCopied] = useState(false);

  const copyToClipboard = useCallback(async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      toast.success('Copied to clipboard');
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error('Failed to copy to clipboard');
      setCopied(false);
    }
  }, []);

  return { copyToClipboard, copied };
}
