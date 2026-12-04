import { Card } from '@/components/common/Card';
import { cn } from '@/utils/helpers';

interface BeforeAfterViewProps {
  originalText: string;
  humanizedText: string;
  className?: string;
}

export function BeforeAfterView({ originalText, humanizedText, className }: BeforeAfterViewProps) {
  return (
    <div className={cn('grid gap-4 md:grid-cols-2', className)}>
      <Card>
        <div className="mb-2 flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-ai" />
          <h3 className="text-sm font-semibold text-text-primary">Original</h3>
        </div>
        <div className="max-h-[400px] overflow-y-auto rounded-lg bg-background p-4 text-sm leading-relaxed text-text-secondary">
          {originalText || <span className="text-text-muted italic">No original text</span>}
        </div>
      </Card>

      <Card>
        <div className="mb-2 flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-human" />
          <h3 className="text-sm font-semibold text-text-primary">Humanized</h3>
        </div>
        <div className="max-h-[400px] overflow-y-auto rounded-lg bg-background p-4 text-sm leading-relaxed text-text-secondary">
          {humanizedText || <span className="text-text-muted italic">No humanized text yet</span>}
        </div>
      </Card>
    </div>
  );
}
