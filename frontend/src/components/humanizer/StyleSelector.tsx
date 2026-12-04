import { Select } from '@/components/common/Select';
import { cn } from '@/utils/helpers';

interface StyleSelectorOption {
  value: string;
  label: string;
}

interface StyleSelectorProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: StyleSelectorOption[];
  className?: string;
}

export function StyleSelector({ label, value, onChange, options, className }: StyleSelectorProps) {
  return (
    <div className={cn(className)}>
      <Select
        label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        options={options}
      />
    </div>
  );
}
