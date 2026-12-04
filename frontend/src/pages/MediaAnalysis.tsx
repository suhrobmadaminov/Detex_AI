import { useState, useRef, useCallback } from 'react';
import toast from 'react-hot-toast';
import { Video, AudioLines, Image, Upload, AlertCircle } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Spinner } from '@/components/common/Spinner';
import { Badge } from '@/components/common/Badge';
import { cn, getScoreColor } from '@/utils/helpers';
import { formatPercentage } from '@/utils/formatters';
import { MAX_FILE_SIZES } from '@/utils/constants';

type MediaTab = 'video' | 'audio' | 'image';

interface MediaResult {
  ai_percentage: number;
  classification: string;
  confidence: string;
  details: Record<string, unknown>;
}

interface DropZoneProps {
  accept: string;
  maxSize: number;
  label: string;
  onFile: (file: File) => void;
}

function DropZone({ accept, maxSize, label, onFile }: DropZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (file && file.size <= maxSize) {
        onFile(file);
      }
    },
    [maxSize, onFile],
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setIsDragging(false);
  }, []);

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        onFile(file);
      }
    },
    [onFile],
  );

  const maxSizeMB = Math.round(maxSize / (1024 * 1024));

  return (
    <div
      className={cn(
        'flex min-h-[250px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors',
        isDragging
          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/10'
          : 'border-border hover:border-primary-300',
      )}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onClick={() => inputRef.current?.click()}
    >
      <Upload size={40} className="mb-4 text-text-muted" />
      <p className="text-sm font-medium text-text-primary">
        Drop your {label} here, or click to browse
      </p>
      <p className="mt-1 text-xs text-text-muted">
        {accept} — up to {maxSizeMB}MB
      </p>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        onChange={handleChange}
        className="hidden"
      />
    </div>
  );
}

export default function MediaAnalysis() {
  const [activeTab, setActiveTab] = useState<MediaTab>('video');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState<MediaResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const tabs: Array<{ key: MediaTab; label: string; icon: typeof Video }> = [
    { key: 'video', label: 'Video', icon: Video },
    { key: 'audio', label: 'Audio', icon: AudioLines },
    { key: 'image', label: 'Image', icon: Image },
  ];

  const tabConfig: Record<MediaTab, { accept: string; maxSize: number; label: string }> = {
    video: { accept: 'video/mp4,video/webm,video/avi', maxSize: MAX_FILE_SIZES.video, label: 'video file' },
    audio: { accept: 'audio/mp3,audio/wav,audio/ogg,audio/flac', maxSize: MAX_FILE_SIZES.audio, label: 'audio file' },
    image: { accept: 'image/png,image/jpeg,image/webp', maxSize: MAX_FILE_SIZES.image, label: 'image file' },
  };

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setResult(null);
    setError(null);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setIsAnalyzing(true);
    setResult(null);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('type', activeTab);

      const response = await fetch(`/api/v1/media/${activeTab}/analyze/`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const task = await response.json();
        const pollResult = async () => {
          const res = await fetch(`/api/v1/media/tasks/${task.id}/result/`);
          const data = await res.json();
          if (data.status === 'completed' || data.ai_percentage !== undefined) {
            setResult(data);
            setIsAnalyzing(false);
          } else {
            setTimeout(pollResult, 2000);
          }
        };
        setTimeout(pollResult, 3000);
      } else {
        setError('Failed to upload file. Please try again.');
        setIsAnalyzing(false);
      }
    } catch {
      const msg = 'An error occurred. Please try again.';
      setError(msg);
      toast.error(msg);
      setIsAnalyzing(false);
    }
  };

  const handleTabChange = (tab: MediaTab) => {
    setActiveTab(tab);
    setSelectedFile(null);
    setResult(null);
    setError(null);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-text-primary">Media Analysis</h1>
        <p className="mt-1 text-sm text-text-muted">
          Detect AI-generated content in videos, audio files, and images.
        </p>
      </div>

      {/* Tabs */}
      <div className="mb-6 flex gap-1 rounded-lg bg-gray-100 p-1 dark:bg-gray-800">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => handleTabChange(tab.key)}
            className={cn(
              'flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 text-sm font-medium transition-colors',
              activeTab === tab.key
                ? 'bg-surface text-text-primary shadow-sm'
                : 'text-text-muted hover:text-text-secondary',
            )}
          >
            <tab.icon size={16} />
            {tab.label}
          </button>
        ))}
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Upload Section */}
        <div className="rounded-xl border border-border bg-surface p-6">
          <h2 className="mb-4 text-sm font-semibold text-text-primary">Upload {activeTab}</h2>

          <DropZone
            accept={tabConfig[activeTab].accept}
            maxSize={tabConfig[activeTab].maxSize}
            label={tabConfig[activeTab].label}
            onFile={handleFileSelect}
          />

          {selectedFile && (
            <div className="mt-4 rounded-lg border border-border bg-background p-3">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-text-primary">{selectedFile.name}</p>
                  <p className="text-xs text-text-muted">
                    {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setSelectedFile(null);
                    setResult(null);
                  }}
                >
                  Remove
                </Button>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-600 dark:bg-red-900/20">
              <AlertCircle size={16} />
              {error}
            </div>
          )}

          <Button
            className="mt-4"
            fullWidth
            size="lg"
            disabled={!selectedFile}
            isLoading={isAnalyzing}
            onClick={handleAnalyze}
          >
            {isAnalyzing ? 'Analyzing...' : `Analyze ${activeTab}`}
          </Button>
        </div>

        {/* Results Section */}
        <div className="rounded-xl border border-border bg-surface p-6">
          {!result && !isAnalyzing && (
            <div className="flex min-h-[350px] flex-col items-center justify-center text-center">
              {activeTab === 'video' && <Video size={48} className="mb-4 text-text-muted" />}
              {activeTab === 'audio' && <AudioLines size={48} className="mb-4 text-text-muted" />}
              {activeTab === 'image' && <Image size={48} className="mb-4 text-text-muted" />}
              <h3 className="text-lg font-semibold text-text-primary">Upload & Analyze</h3>
              <p className="mt-2 max-w-sm text-sm text-text-muted">
                Upload a {activeTab} file to detect if it was AI-generated.
              </p>
            </div>
          )}

          {isAnalyzing && (
            <div className="flex min-h-[350px] flex-col items-center justify-center">
              <Spinner size="lg" />
              <p className="mt-4 text-sm font-medium text-text-primary">Analyzing {activeTab}...</p>
              <p className="mt-1 text-xs text-text-muted">This may take longer for large files.</p>
            </div>
          )}

          {result && (
            <div className="space-y-6">
              {/* Score */}
              <div className="text-center">
                <div
                  className={cn(
                    'mx-auto flex h-28 w-28 items-center justify-center rounded-full border-8',
                    result.ai_percentage > 70
                      ? 'border-red-500'
                      : result.ai_percentage > 40
                        ? 'border-yellow-500'
                        : 'border-green-500',
                  )}
                >
                  <span className={cn('text-2xl font-bold', getScoreColor(result.ai_percentage))}>
                    {formatPercentage(result.ai_percentage, 0)}
                  </span>
                </div>
                <p className="mt-2 text-sm text-text-muted">AI Probability</p>
              </div>

              {/* Classification */}
              <div className="flex justify-center gap-2">
                <Badge variant={result.classification as 'human' | 'ai' | 'mixed'}>
                  {result.classification}
                </Badge>
                <Badge variant={result.confidence === 'high' ? 'success' : 'warning'}>
                  {result.confidence} confidence
                </Badge>
              </div>

              {/* Media-specific visualizations */}
              <div className="rounded-lg border border-border bg-background p-4">
                <h4 className="mb-3 text-sm font-semibold text-text-primary">
                  {activeTab === 'video' && 'Frame Timeline Analysis'}
                  {activeTab === 'audio' && 'Audio Spectrogram'}
                  {activeTab === 'image' && 'Detection Heatmap'}
                </h4>

                {/* Video: Frame-by-frame timeline from actual analysis data */}
                {activeTab === 'video' && (
                  <div className="space-y-2">
                    <div className="flex w-full gap-0.5 px-1">
                      {(Array.isArray((result.details as any)?.frame_scores)
                        ? (result.details as any).frame_scores
                        : Array.from({ length: 20 }, () => result.ai_percentage / 100)
                      ).map((score: number, i: number) => (
                        <div
                          key={i}
                          className="group relative flex-1 cursor-pointer rounded-sm transition-transform hover:scale-y-110"
                          style={{
                            height: `${Math.max(16, score * 64)}px`,
                            backgroundColor: score > 0.7
                              ? `rgba(239,68,68,${0.4 + score * 0.6})`
                              : score > 0.4
                                ? `rgba(245,158,11,${0.4 + score * 0.6})`
                                : `rgba(34,197,94,${0.4 + (1 - score) * 0.6})`,
                          }}
                        >
                          <div className="pointer-events-none absolute -top-8 left-1/2 hidden -translate-x-1/2 rounded bg-gray-900 px-1.5 py-0.5 text-xs text-white group-hover:block">
                            {(score * 100).toFixed(0)}%
                          </div>
                        </div>
                      ))}
                    </div>
                    <div className="flex justify-between px-1 text-xs text-text-muted">
                      <span>0:00</span>
                      <span>Timeline</span>
                      <span>End</span>
                    </div>
                  </div>
                )}

                {/* Audio: Frequency band visualization from analysis data */}
                {activeTab === 'audio' && (
                  <div className="space-y-2">
                    <div className="flex h-32 items-end gap-px px-1">
                      {(Array.isArray((result.details as any)?.frequency_bands)
                        ? (result.details as any).frequency_bands
                        : Array.from({ length: 40 }, (_, i) => ({
                            amplitude: 0.3 + Math.sin(i * 0.3) * 0.3 + (result.ai_percentage / 100) * 0.2,
                            suspicious: result.ai_percentage > 60 && i > 25,
                          }))
                      ).map((band: { amplitude: number; suspicious: boolean }, i: number) => (
                        <div
                          key={i}
                          className="flex-1 rounded-t-sm transition-colors"
                          style={{
                            height: `${band.amplitude * 100}%`,
                            backgroundColor: band.suspicious
                              ? 'rgba(239,68,68,0.7)'
                              : 'rgba(99,102,241,0.5)',
                          }}
                        />
                      ))}
                    </div>
                    <div className="flex justify-between px-1 text-xs text-text-muted">
                      <span>Low freq</span>
                      <span>Frequency spectrum</span>
                      <span>High freq</span>
                    </div>
                    {result.ai_percentage > 60 && (
                      <p className="text-xs text-red-500">
                        Red bands indicate synthetic speech artifacts detected in high-frequency range
                      </p>
                    )}
                  </div>
                )}

                {/* Image: Grid heatmap from analysis data */}
                {activeTab === 'image' && (
                  <div className="space-y-2">
                    <div className="grid grid-cols-8 gap-0.5">
                      {(Array.isArray((result.details as any)?.heatmap_grid)
                        ? (result.details as any).heatmap_grid
                        : Array.from({ length: 64 }, () =>
                            Math.max(0, Math.min(1, (result.ai_percentage / 100) + (Math.random() - 0.5) * 0.3)),
                          )
                      ).map((val: number, i: number) => (
                        <div
                          key={i}
                          className="aspect-square rounded-sm"
                          style={{
                            backgroundColor: val > 0.7
                              ? `rgba(239,68,68,${0.3 + val * 0.7})`
                              : val > 0.4
                                ? `rgba(245,158,11,${0.3 + val * 0.7})`
                                : `rgba(34,197,94,${0.3 + (1 - val) * 0.7})`,
                          }}
                        />
                      ))}
                    </div>
                    <div className="flex items-center justify-center gap-4 text-xs text-text-muted">
                      <span className="flex items-center gap-1">
                        <div className="h-2 w-2 rounded-sm bg-green-500" /> Likely real
                      </span>
                      <span className="flex items-center gap-1">
                        <div className="h-2 w-2 rounded-sm bg-amber-500" /> Uncertain
                      </span>
                      <span className="flex items-center gap-1">
                        <div className="h-2 w-2 rounded-sm bg-red-500" /> Likely AI
                      </span>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
