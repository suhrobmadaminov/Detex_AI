import { useState, useEffect } from 'react';
import { useTelegram } from '../hooks/useTelegram';
import tgApiClient from '../api/client';
import TGResult from './TGResult';

interface ScanResult {
  ai_percentage: number;
  human_percentage: number;
  classification: string;
  confidence: string;
  sentence_scores: Array<{
    text: string;
    index: number;
    score: number;
    label: string;
  }>;
}

export default function TGScanner() {
  const { haptic, mainButton } = useTelegram();
  const [text, setText] = useState('');
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0;
  const canScan = wordCount >= 50;

  const handleScan = async () => {
    if (!canScan) return;
    setIsScanning(true);
    setResult(null);
    setError(null);
    haptic?.impactOccurred('medium');

    try {
      const response = await tgApiClient.post('/v1/detection/text/', {
        text,
        language: 'auto',
      });

      const scanId = response.data.id;

      const pollResult = async () => {
        try {
          const res = await tgApiClient.get(`/v1/detection/scans/${scanId}/result/`);
          if (res.data.status === 'completed' || res.data.ai_percentage !== undefined) {
            setResult(res.data);
            setIsScanning(false);
            haptic?.notificationOccurred('success');
          } else {
            setTimeout(pollResult, 1000);
          }
        } catch {
          setError('Failed to fetch results. Please try again.');
          setIsScanning(false);
          haptic?.notificationOccurred('error');
        }
      };

      setTimeout(pollResult, 1500);
    } catch {
      setError('Failed to start scan. Please try again.');
      setIsScanning(false);
      haptic?.notificationOccurred('error');
    }
  };

  // Show/hide MainButton based on scan readiness
  useEffect(() => {
    if (!mainButton) return;

    if (canScan && !isScanning && !result) {
      mainButton.setText('Scan Text');
      mainButton.show();
      mainButton.onClick(handleScan);
      return () => {
        mainButton.offClick(handleScan);
      };
    } else {
      mainButton.hide();
    }
  }, [canScan, isScanning, result, mainButton]);

  const handleReset = () => {
    setText('');
    setResult(null);
    setError(null);
    haptic?.selectionChanged();
  };

  return (
    <div className="tg-scanner">
      <h2 className="tg-heading">AI Content Scanner</h2>
      <p className="tg-hint">Paste your text below to check if it was written by AI.</p>

      <textarea
        className="tg-textarea"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Paste your text here (minimum 50 words)..."
        rows={8}
        disabled={isScanning}
      />

      <div className="tg-meta">
        <span>{wordCount} words</span>
        {wordCount > 0 && wordCount < 50 && (
          <span className="tg-warning">Need at least 50 words</span>
        )}
      </div>

      {!mainButton && (
        <button
          className="tg-button"
          onClick={handleScan}
          disabled={!canScan || isScanning}
        >
          {isScanning ? 'Scanning...' : 'Scan Text'}
        </button>
      )}

      {isScanning && (
        <div className="tg-loading">
          <div className="tg-spinner" />
          <span>Analyzing your text...</span>
        </div>
      )}

      {error && <div className="tg-error">{error}</div>}

      {result && (
        <>
          <TGResult
            aiPercentage={result.ai_percentage}
            classification={result.classification}
            confidence={result.confidence}
            sentenceScores={result.sentence_scores}
          />
          <button className="tg-button tg-button--secondary" onClick={handleReset}>
            New Scan
          </button>
        </>
      )}
    </div>
  );
}
