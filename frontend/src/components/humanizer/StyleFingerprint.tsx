import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Fingerprint, Upload, Trash2, CheckCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Card } from '@/components/common/Card';
import { Textarea } from '@/components/common/Textarea';
import { Badge } from '@/components/common/Badge';
import {
  uploadStyleSamples,
  getStyleFingerprint,
  deleteStyleFingerprint,
} from '@/api/humanizer';
import { cn } from '@/utils/helpers';
import toast from 'react-hot-toast';

interface StyleFingerprintProps {
  className?: string;
}

export function StyleFingerprint({ className }: StyleFingerprintProps) {
  const queryClient = useQueryClient();
  const [sampleText, setSampleText] = useState('');

  const fingerprintQuery = useQuery({
    queryKey: ['styleFingerprint'],
    queryFn: getStyleFingerprint,
    retry: false,
  });

  const uploadMutation = useMutation({
    mutationFn: (texts: string[]) => uploadStyleSamples(texts),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['styleFingerprint'] });
      setSampleText('');
      toast.success('Style samples uploaded successfully');
    },
    onError: () => {
      toast.error('Failed to upload style samples');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteStyleFingerprint,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['styleFingerprint'] });
      toast.success('Style fingerprint deleted');
    },
    onError: () => {
      toast.error('Failed to delete style fingerprint');
    },
  });

  const fingerprint = fingerprintQuery.data;

  const handleUpload = () => {
    const texts = sampleText
      .split('\n---\n')
      .map((t) => t.trim())
      .filter((t) => t.length > 0);

    if (texts.length === 0) {
      toast.error('Please provide at least one writing sample');
      return;
    }

    uploadMutation.mutate(texts);
  };

  return (
    <div className={cn('space-y-4', className)}>
      {/* Current fingerprint status */}
      {fingerprint && (
        <Card>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Fingerprint size={20} className="text-primary-600" />
              <div>
                <h4 className="text-sm font-medium text-text-primary">Style Fingerprint</h4>
                <p className="text-xs text-text-muted">
                  {fingerprint.sample_count} samples analyzed
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={fingerprint.status === 'ready' ? 'success' : 'warning'}>
                {fingerprint.status === 'ready' && <CheckCircle size={12} className="mr-1" />}
                {fingerprint.status === 'building' && <Loader2 size={12} className="mr-1 animate-spin" />}
                {fingerprint.status}
              </Badge>
              <Button
                variant="ghost"
                size="sm"
                leftIcon={<Trash2 size={14} />}
                onClick={() => deleteMutation.mutate()}
                isLoading={deleteMutation.isPending}
                className="text-red-600 hover:text-red-700"
              >
                Delete
              </Button>
            </div>
          </div>
        </Card>
      )}

      {/* Upload samples */}
      <Card>
        <h4 className="mb-2 text-sm font-medium text-text-primary">Upload Writing Samples</h4>
        <p className="mb-3 text-xs text-text-muted">
          Paste your writing samples below. Separate multiple samples with a line containing only "---".
        </p>
        <Textarea
          value={sampleText}
          onChange={(e) => setSampleText(e.target.value)}
          placeholder="Paste your writing sample here...&#10;---&#10;Paste another sample here..."
          rows={8}
          className="mb-3"
        />
        <Button
          onClick={handleUpload}
          isLoading={uploadMutation.isPending}
          leftIcon={<Upload size={14} />}
          disabled={!sampleText.trim()}
        >
          Upload Samples
        </Button>
      </Card>
    </div>
  );
}
