/** Get Tailwind color class for AI detection score (0-100). */
export function getScoreColor(score: number): string {
  if (score <= 30) return 'text-human';
  if (score <= 50) return 'text-mixed';
  if (score <= 70) return 'text-orange-500';
  return 'text-ai';
}

/** Get Tailwind background color class for AI detection score. */
export function getScoreBgColor(score: number): string {
  if (score <= 30) return 'bg-human';
  if (score <= 50) return 'bg-mixed';
  if (score <= 70) return 'bg-orange-500';
  return 'bg-ai';
}

/** Get hex color string for AI detection score. */
export function getScoreHexColor(score: number): string {
  if (score <= 30) return '#10B981';
  if (score <= 50) return '#F59E0B';
  if (score <= 70) return '#F97316';
  return '#EF4444';
}

/** Get Tailwind color class for classification label. */
export function getClassificationColor(label: string): string {
  switch (label) {
    case 'human':
      return 'text-human';
    case 'ai':
      return 'text-ai';
    case 'mixed':
      return 'text-mixed';
    case 'ai_paraphrased':
    case 'paraphrased':
      return 'text-paraphrased';
    default:
      return 'text-text-secondary';
  }
}

/** Get Tailwind badge color classes for classification label. */
export function getClassificationBadgeColors(label: string): string {
  switch (label) {
    case 'human':
      return 'bg-human-light text-human-dark';
    case 'ai':
      return 'bg-ai-light text-ai-dark';
    case 'mixed':
      return 'bg-mixed-light text-mixed-dark';
    case 'ai_paraphrased':
    case 'paraphrased':
      return 'bg-paraphrased-light text-paraphrased-dark';
    default:
      return 'bg-gray-100 text-gray-800';
  }
}
