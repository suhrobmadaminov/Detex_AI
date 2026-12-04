import { useEffect, useState, useCallback, useRef } from 'react';
import { Check, Loader2, AlertCircle } from 'lucide-react';
import { cn } from '@/utils/helpers';
import { Spinner } from '@/components/common/Spinner';
import { API_BASE_URL, WS_BASE_URL } from '@/utils/constants';

interface LayerStatus {
  name: string;
  label: string;
  completed: boolean;
  score?: number;
  failed?: boolean;
}

interface ScanProgressProps {
  scanId?: string;
  className?: string;
  onComplete?: () => void;
}

export function ScanProgress({ scanId, className, onComplete }: ScanProgressProps) {
  const [layers, setLayers] = useState<LayerStatus[]>([
    { name: 'statistical', label: 'Statistical analysis', completed: false },
    { name: 'classifier', label: 'Deep learning analysis', completed: false },
  ]);

  const [currentLayer, setCurrentLayer] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const updateLayerStatus = useCallback(
    (layerName: string, score: number, failed = false) => {
      setLayers((prev) =>
        prev.map((l) =>
          l.name === layerName ? { ...l, completed: !failed, score, failed } : l,
        ),
      );
      setCurrentLayer((prev) => {
        const idx = layers.findIndex((l) => l.name === layerName);
        return idx >= 0 ? Math.max(prev, idx + 1) : prev;
      });
    },
    [layers],
  );

  // Try WebSocket first, fall back to HTTP polling
  useEffect(() => {
    if (!scanId) return;

    let cancelled = false;

    // Attempt WebSocket connection for real-time updates
    const token = localStorage.getItem('detex_access_token');
    if (WS_BASE_URL) {
      try {
        const ws = new WebSocket(`${WS_BASE_URL}/ws/scan/${scanId}/?token=${token || ''}`);
        wsRef.current = ws;

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'layer_complete') {
              updateLayerStatus(data.layer, data.score);
            } else if (data.type === 'scan_complete') {
              onComplete?.();
            } else if (data.type === 'scan_error') {
              setError(data.message || 'Analysis failed');
            }
          } catch {
            // ignore parse errors
          }
        };

        ws.onerror = () => {
          // WebSocket failed — fall back to polling
          ws.close();
          startPolling();
        };

        ws.onclose = () => {
          wsRef.current = null;
        };

        return () => {
          cancelled = true;
          ws.close();
          if (pollRef.current) clearInterval(pollRef.current);
        };
      } catch {
        // WebSocket not available — fall back to polling
        startPolling();
      }
    } else {
      startPolling();
    }

    function startPolling() {
      if (cancelled || pollRef.current) return;

      pollRef.current = setInterval(async () => {
        try {
          const res = await fetch(`${API_BASE_URL}/api/v1/detection/scans/${scanId}/result/`, {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
          });
          if (!res.ok) return;

          const data = await res.json();

          // Update layer statuses from server response
          if (data.layer_details) {
            for (const [name, detail] of Object.entries(data.layer_details as Record<string, any>)) {
              const status = detail.status;
              if (status === 'not_active') continue;
              const score = typeof detail.score === 'number' ? detail.score : 0;
              const failed = status === 'failed';
              updateLayerStatus(name, score, failed);
            }
          }

          // Scan completed
          if (data.ai_score !== undefined || data.status === 'completed') {
            if (pollRef.current) clearInterval(pollRef.current);
            pollRef.current = null;
            onComplete?.();
          }

          // Scan failed
          if (data.status === 'failed') {
            if (pollRef.current) clearInterval(pollRef.current);
            pollRef.current = null;
            setError(data.message || 'Analysis failed. Please try again.');
          }
        } catch {
          // Network error — keep polling
        }
      }, 2000);
    }

    return () => {
      cancelled = true;
      if (wsRef.current) wsRef.current.close();
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [scanId, onComplete, updateLayerStatus]);

  if (error) {
    return (
      <div className={cn('space-y-3', className)}>
        <div className="flex items-center gap-2 text-red-500">
          <AlertCircle size={16} />
          <span className="text-sm font-medium">{error}</span>
        </div>
      </div>
    );
  }

  return (
    <div className={cn('space-y-3', className)}>
      <div className="flex items-center gap-2">
        <Spinner size="sm" />
        <span className="text-sm font-medium text-text-primary">Analyzing text...</span>
      </div>

      <div className="space-y-2">
        {layers.map((layer, index) => (
          <div
            key={layer.name}
            className={cn(
              'flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors',
              layer.failed
                ? 'bg-red-50 text-red-600 dark:bg-red-900/20'
                : layer.completed
                  ? 'bg-human-light/30 text-human-dark'
                  : index === currentLayer
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-text-muted',
            )}
          >
            {layer.failed ? (
              <AlertCircle size={16} className="text-red-500" />
            ) : layer.completed ? (
              <Check size={16} className="text-human" />
            ) : index === currentLayer ? (
              <Loader2 size={16} className="animate-spin text-primary-500" />
            ) : (
              <div className="h-4 w-4 rounded-full border border-gray-300" />
            )}
            <span>
              Layer {index + 1}: {layer.label}
            </span>
            {layer.completed && layer.score !== undefined && (
              <span className="ml-auto text-xs">{(layer.score * 100).toFixed(0)}%</span>
            )}
            {layer.failed && (
              <span className="ml-auto text-xs">failed — using fallback</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
