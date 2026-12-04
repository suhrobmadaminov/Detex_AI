import { Textarea } from '@/components/common/Textarea';
import { StyleSelector } from './StyleSelector';
import { useHumanizerStore } from '@/store/useHumanizerStore';
import { cn } from '@/utils/helpers';

interface HumanizerInputProps {
  className?: string;
}

export function HumanizerInput({ className }: HumanizerInputProps) {
  const originalText = useHumanizerStore((s) => s.originalText);
  const setOriginalText = useHumanizerStore((s) => s.setOriginalText);
  const settings = useHumanizerStore((s) => s.settings);
  const setSettings = useHumanizerStore((s) => s.setSettings);

  const wordCount = originalText.trim() ? originalText.trim().split(/\s+/).length : 0;

  return (
    <div className={cn('space-y-4', className)}>
      <Textarea
        value={originalText}
        onChange={(e) => setOriginalText(e.target.value)}
        placeholder="Paste the AI-generated text you want to humanize..."
        rows={10}
        className="min-h-[200px] resize-y"
      />

      <div className="flex items-center justify-between text-xs text-text-muted">
        <span>{wordCount.toLocaleString()} words</span>
      </div>

      {/* Settings panel */}
      <div className="rounded-lg border border-border p-4">
        <h4 className="mb-3 text-sm font-medium text-text-primary">Humanization Settings</h4>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <StyleSelector
            label="Readability"
            value={settings.readability}
            onChange={(v) => setSettings({ readability: v as 'simple' | 'moderate' | 'advanced' })}
            options={[
              { value: 'simple', label: 'Simple' },
              { value: 'moderate', label: 'Moderate' },
              { value: 'advanced', label: 'Advanced' },
            ]}
          />
          <StyleSelector
            label="Purpose"
            value={settings.purpose}
            onChange={(v) => setSettings({ purpose: v as 'general' | 'academic' | 'creative' | 'business' })}
            options={[
              { value: 'general', label: 'General' },
              { value: 'academic', label: 'Academic' },
              { value: 'creative', label: 'Creative' },
              { value: 'business', label: 'Business' },
            ]}
          />
          <StyleSelector
            label="Intensity"
            value={settings.intensity}
            onChange={(v) => setSettings({ intensity: v as 'light' | 'medium' | 'aggressive' })}
            options={[
              { value: 'light', label: 'Light' },
              { value: 'medium', label: 'Medium' },
              { value: 'aggressive', label: 'Aggressive' },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
