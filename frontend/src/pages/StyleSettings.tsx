import { PageContainer } from '@/components/layout/PageContainer';
import { StyleFingerprint } from '@/components/humanizer/StyleFingerprint';
import { Card } from '@/components/common/Card';
import { Toggle } from '@/components/common/Toggle';
import { useHumanizerStore } from '@/store/useHumanizerStore';

export default function StyleSettings() {
  const settings = useHumanizerStore((s) => s.settings);
  const setSettings = useHumanizerStore((s) => s.setSettings);

  return (
    <PageContainer>
      <div className="mx-auto max-w-3xl">
        <div className="mb-6">
          <h1 className="text-xl font-semibold text-text-primary">Style Settings</h1>
          <p className="mt-1 text-sm text-text-muted">
            Manage your writing style fingerprint for personalized humanization.
          </p>
        </div>

        {/* Toggle usage */}
        <Card className="mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-medium text-text-primary">Use Style Fingerprint</h3>
              <p className="mt-0.5 text-xs text-text-muted">
                When enabled, the humanizer will adapt output to match your writing style.
              </p>
            </div>
            <Toggle
              checked={settings.useStyleFingerprint}
              onChange={(checked) => setSettings({ useStyleFingerprint: checked })}
            />
          </div>
        </Card>

        {/* Fingerprint management */}
        <StyleFingerprint />
      </div>
    </PageContainer>
  );
}
