import { useState, useRef, type ReactNode } from 'react';
import { cn } from '@/utils/helpers';

type TooltipPosition = 'top' | 'bottom' | 'left' | 'right';

interface TooltipProps {
  content: string;
  position?: TooltipPosition;
  children: ReactNode;
  className?: string;
}

const positionStyles: Record<TooltipPosition, string> = {
  top: 'bottom-full left-1/2 -translate-x-1/2 mb-2',
  bottom: 'top-full left-1/2 -translate-x-1/2 mt-2',
  left: 'right-full top-1/2 -translate-y-1/2 mr-2',
  right: 'left-full top-1/2 -translate-y-1/2 ml-2',
};

const arrowStyles: Record<TooltipPosition, string> = {
  top: 'top-full left-1/2 -translate-x-1/2 border-t-navy border-x-transparent border-b-transparent',
  bottom: 'bottom-full left-1/2 -translate-x-1/2 border-b-navy border-x-transparent border-t-transparent',
  left: 'left-full top-1/2 -translate-y-1/2 border-l-navy border-y-transparent border-r-transparent',
  right: 'right-full top-1/2 -translate-y-1/2 border-r-navy border-y-transparent border-l-transparent',
};

export function Tooltip({ content, position = 'top', children, className }: TooltipProps) {
  const [visible, setVisible] = useState(false);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const show = () => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setVisible(true);
  };

  const hide = () => {
    timeoutRef.current = setTimeout(() => setVisible(false), 100);
  };

  return (
    <div
      className={cn('relative inline-flex', className)}
      onMouseEnter={show}
      onMouseLeave={hide}
      onFocus={show}
      onBlur={hide}
    >
      {children}
      {visible && (
        <div
          className={cn(
            'absolute z-50 whitespace-nowrap rounded-lg bg-navy px-3 py-1.5 text-xs text-white shadow-lg',
            positionStyles[position],
          )}
          role="tooltip"
        >
          {content}
          <span
            className={cn('absolute h-0 w-0 border-4', arrowStyles[position])}
          />
        </div>
      )}
    </div>
  );
}
