import { cn } from '@/utils/helpers';

interface CheckboxProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  disabled?: boolean;
  className?: string;
  id?: string;
}

export function Checkbox({ checked, onChange, label, disabled = false, className, id }: CheckboxProps) {
  const checkboxId = id || label?.toLowerCase().replace(/\s+/g, '-');

  return (
    <label
      htmlFor={checkboxId}
      className={cn(
        'inline-flex cursor-pointer items-center gap-2',
        disabled && 'cursor-not-allowed opacity-50',
        className,
      )}
    >
      <input
        type="checkbox"
        id={checkboxId}
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        disabled={disabled}
        className={cn(
          'h-4 w-4 rounded border-border text-primary-600',
          'focus:ring-2 focus:ring-primary-500/20 focus:ring-offset-0',
          'disabled:cursor-not-allowed',
        )}
      />
      {label && <span className="text-sm text-text-primary">{label}</span>}
    </label>
  );
}
