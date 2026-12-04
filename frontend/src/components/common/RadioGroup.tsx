import { cn } from '@/utils/helpers';

interface RadioOption {
  value: string;
  label: string;
}

interface RadioGroupProps {
  options: RadioOption[];
  value: string;
  onChange: (value: string) => void;
  name: string;
  disabled?: boolean;
  className?: string;
  direction?: 'horizontal' | 'vertical';
}

export function RadioGroup({
  options,
  value,
  onChange,
  name,
  disabled = false,
  className,
  direction = 'vertical',
}: RadioGroupProps) {
  return (
    <div
      className={cn(
        'flex gap-3',
        direction === 'vertical' ? 'flex-col' : 'flex-row flex-wrap',
        className,
      )}
      role="radiogroup"
    >
      {options.map((option) => (
        <label
          key={option.value}
          className={cn(
            'inline-flex cursor-pointer items-center gap-2',
            disabled && 'cursor-not-allowed opacity-50',
          )}
        >
          <input
            type="radio"
            name={name}
            value={option.value}
            checked={value === option.value}
            onChange={() => onChange(option.value)}
            disabled={disabled}
            className={cn(
              'h-4 w-4 border-border text-primary-600',
              'focus:ring-2 focus:ring-primary-500/20 focus:ring-offset-0',
            )}
          />
          <span className="text-sm text-text-primary">{option.label}</span>
        </label>
      ))}
    </div>
  );
}
