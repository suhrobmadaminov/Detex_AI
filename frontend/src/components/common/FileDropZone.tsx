import { useCallback, useState, type DragEvent } from 'react';
import { Upload } from 'lucide-react';
import { cn } from '@/utils/helpers';

import { Button } from './Button';

interface FileDropZoneProps {
  onFileSelect: (file: File) => void;
  accept?: string;
  maxSizeMB?: number;
  label?: string;
  sublabel?: string;
  className?: string;
}

export function FileDropZone({
  onFileSelect,
  accept = '.pdf,.docx,.doc,.txt',
  maxSizeMB = 50,
  label = 'Drop your file here, or browse',
  sublabel,
  className,
}: FileDropZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDrop = useCallback(
    (e: DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      setError(null);

      const file = e.dataTransfer.files[0];
      if (!file) return;

      if (file.size > maxSizeMB * 1024 * 1024) {
        setError(`File too large. Maximum ${maxSizeMB}MB.`);
        return;
      }

      onFileSelect(file);
    },
    [onFileSelect, maxSizeMB],
  );

  const handleFileInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setError(null);
      const file = e.target.files?.[0];
      if (!file) return;

      if (file.size > maxSizeMB * 1024 * 1024) {
        setError(`File too large. Maximum ${maxSizeMB}MB.`);
        return;
      }

      onFileSelect(file);
    },
    [onFileSelect, maxSizeMB],
  );

  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center transition-colors',
        isDragging ? 'border-primary-500 bg-primary-50' : 'border-border',
        className,
      )}
      onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
    >
      <Upload size={40} className="mb-4 text-text-muted" />
      <p className="text-sm font-medium text-text-primary">{label}</p>
      {sublabel && <p className="mt-1 text-xs text-text-muted">{sublabel}</p>}
      <p className="mt-1 text-xs text-text-muted">Up to {maxSizeMB}MB</p>

      <label className="mt-4">
        <input
          type="file"
          accept={accept}
          onChange={handleFileInput}
          className="hidden"
        />
        <Button variant="outline" size="sm" type="button" onClick={() => {}}>
          Browse Files
        </Button>
      </label>

      {error && <p className="mt-2 text-xs text-red-600">{error}</p>}
    </div>
  );
}
