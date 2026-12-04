import { cn } from '@/utils/helpers';

interface SocialDividerProps {
  text?: string;
  className?: string;
}

export function SocialDivider({ text = 'or', className }: SocialDividerProps) {
  return (
    <div className={cn('relative my-6', className)}>
      <div className="absolute inset-0 flex items-center">
        <div className="w-full border-t border-border" />
      </div>
      <div className="relative flex justify-center">
        <span className="bg-surface px-3 text-sm text-text-muted">{text}</span>
      </div>
    </div>
  );
}
