import { useState, useEffect } from 'react';
import { useTelegram } from '../hooks/useTelegram';
import tgApiClient from '../api/client';

export default function TGHumanizer() {
  const { haptic, mainButton } = useTelegram();
  const [inputText, setInputText] = useState('');
  const [outputText, setOutputText] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const wordCount = inputText.trim() ? inputText.trim().split(/\s+/).length : 0;
  const canHumanize = wordCount >= 20;

  const handleHumanize = async () => {
    if (!canHumanize) return;
    setIsProcessing(true);
    setOutputText('');
    setError(null);
    haptic?.impactOccurred('medium');

    try {
      const response = await tgApiClient.post('/v1/humanizer/humanize/', {
        text: inputText,
        intensity: 'balanced',
        language: 'auto',
      });

      const taskId = response.data.id;

      const pollResult = async () => {
        try {
          const res = await tgApiClient.get(`/v1/humanizer/tasks/${taskId}/result/`);
          if (res.data.status === 'completed' || res.data.humanized_text) {
            setOutputText(res.data.humanized_text);
            setIsProcessing(false);
            haptic?.notificationOccurred('success');
          } else {
            setTimeout(pollResult, 1500);
          }
        } catch {
          setError('Failed to fetch result. Please try again.');
          setIsProcessing(false);
          haptic?.notificationOccurred('error');
        }
      };

      setTimeout(pollResult, 2000);
    } catch {
      setError('Failed to start humanization. Please try again.');
      setIsProcessing(false);
      haptic?.notificationOccurred('error');
    }
  };

  // Show/hide MainButton
  useEffect(() => {
    if (!mainButton) return;

    if (canHumanize && !isProcessing && !outputText) {
      mainButton.setText('Humanize Text');
      mainButton.show();
      mainButton.onClick(handleHumanize);
      return () => {
        mainButton.offClick(handleHumanize);
      };
    } else {
      mainButton.hide();
    }
  }, [canHumanize, isProcessing, outputText, mainButton]);

  const handleCopy = () => {
    navigator.clipboard.writeText(outputText);
    haptic?.notificationOccurred('success');
  };

  const handleReset = () => {
    setInputText('');
    setOutputText('');
    setError(null);
    haptic?.selectionChanged();
  };

  return (
    <div className="tg-humanizer">
      <h2 className="tg-heading">AI Humanizer</h2>
      <p className="tg-hint">Transform AI-generated text to sound more natural and human.</p>

      <textarea
        className="tg-textarea"
        value={inputText}
        onChange={(e) => setInputText(e.target.value)}
        placeholder="Paste AI-generated text here (minimum 20 words)..."
        rows={6}
        disabled={isProcessing}
      />

      <div className="tg-meta">
        <span>{wordCount} words</span>
        {wordCount > 0 && wordCount < 20 && (
          <span className="tg-warning">Need at least 20 words</span>
        )}
      </div>

      {!mainButton && (
        <button
          className="tg-button"
          onClick={handleHumanize}
          disabled={!canHumanize || isProcessing}
        >
          {isProcessing ? 'Humanizing...' : 'Humanize Text'}
        </button>
      )}

      {isProcessing && (
        <div className="tg-loading">
          <div className="tg-spinner" />
          <span>Humanizing your text...</span>
        </div>
      )}

      {error && <div className="tg-error">{error}</div>}

      {outputText && (
        <div className="tg-result-section">
          <h3 className="tg-subheading">Humanized Result</h3>
          <div className="tg-output-box">{outputText}</div>
          <div className="tg-actions">
            <button className="tg-button" onClick={handleCopy}>
              Copy Result
            </button>
            <button className="tg-button tg-button--secondary" onClick={handleReset}>
              Start Over
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
