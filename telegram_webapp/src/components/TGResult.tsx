interface TGResultProps {
  aiPercentage: number;
  classification: string;
  confidence: string;
  sentenceScores?: Array<{
    text: string;
    index: number;
    score: number;
    label: string;
  }>;
}

const CLASSIFICATION_LABELS: Record<string, string> = {
  human: 'Human Written',
  ai: 'AI Detected',
  mixed: 'Mixed Content',
  ai_paraphrased: 'AI-Paraphrased',
};

function getScoreClass(score: number): string {
  if (score > 70) return 'tg-score--ai';
  if (score > 40) return 'tg-score--mixed';
  return 'tg-score--human';
}

function getSentenceClass(score: number): string {
  if (score > 0.7) return 'tg-sentence--ai';
  if (score > 0.4) return 'tg-sentence--mixed';
  return 'tg-sentence--human';
}

function getClassificationClass(classification: string): string {
  switch (classification) {
    case 'ai':
      return 'tg-badge--ai';
    case 'mixed':
      return 'tg-badge--mixed';
    case 'ai_paraphrased':
      return 'tg-badge--mixed';
    case 'human':
      return 'tg-badge--human';
    default:
      return '';
  }
}

export default function TGResult({
  aiPercentage,
  classification,
  confidence,
  sentenceScores,
}: TGResultProps) {
  return (
    <div className="tg-result">
      {/* Score Gauge */}
      <div className="tg-score-container">
        <div className={`tg-score-circle ${getScoreClass(aiPercentage)}`}>
          <span className="tg-score-value">{Math.round(aiPercentage)}%</span>
          <span className="tg-score-label">AI Score</span>
        </div>
      </div>

      {/* Classification Badges */}
      <div className="tg-badges">
        <span className={`tg-badge ${getClassificationClass(classification)}`}>
          {CLASSIFICATION_LABELS[classification] || classification}
        </span>
        <span className={`tg-badge ${confidence === 'high' ? 'tg-badge--success' : 'tg-badge--warning'}`}>
          {confidence} confidence
        </span>
      </div>

      {/* Sentence Heatmap */}
      {sentenceScores && sentenceScores.length > 0 && (
        <div className="tg-heatmap">
          <h3 className="tg-subheading">Sentence Analysis</h3>
          <div className="tg-heatmap-content">
            {sentenceScores.map((sent) => (
              <span
                key={sent.index}
                className={`tg-sentence ${getSentenceClass(sent.score)}`}
                title={`AI: ${Math.round(sent.score * 100)}%`}
              >
                {sent.text}{' '}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
