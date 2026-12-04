import { useMemo } from 'react';
import { Textarea } from '@/components/common/Textarea';
import { Badge } from '@/components/common/Badge';
import { cn } from '@/utils/helpers';
import { MIN_WORDS_FOR_SCAN } from '@/utils/constants';

interface TextInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  className?: string;
  minWords?: number;
}

export function TextInput({
  value,
  onChange,
  placeholder = 'Paste your text here to detect AI-generated content...',
  disabled = false,
  className,
  minWords = MIN_WORDS_FOR_SCAN,
}: TextInputProps) {
  const stats = useMemo(() => {
    const words = value.trim() ? value.trim().split(/\s+/).length : 0;
    const characters = value.length;
    return { words, characters };
  }, [value]);

  const isBelowMin = stats.words > 0 && stats.words < minWords;

  return (
    <div className={cn('space-y-2', className)}>
      <Textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        rows={10}
        className="min-h-[200px] resize-y font-sans text-sm leading-relaxed"
      />

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {isBelowMin && (
            <Badge variant="warning">
              Minimum {minWords} words required
            </Badge>
          )}
        </div>
        <div className="flex items-center gap-3 text-xs text-text-muted">
          <span>{stats.words.toLocaleString()} words</span>
          <span>{stats.characters.toLocaleString()} characters</span>
        </div>
      </div>
    </div>
  );
}
