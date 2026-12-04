import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/** Merge Tailwind classes with clsx for conditional styling. */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

/** Sleep for a given number of milliseconds. */
export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/** Generate a random string ID. */
export function generateId(length = 8): string {
  return Math.random().toString(36).substring(2, 2 + length);
}

/** Get color for AI detection score (0-100). */
export function getScoreColor(score: number): string {
  if (score <= 30) return 'text-human';
  if (score <= 50) return 'text-mixed';
  if (score <= 70) return 'text-orange-500';
  return 'text-ai';
}

/** Get background color for AI detection score. */
export function getScoreBgColor(score: number): string {
  if (score <= 30) return 'bg-human-light';
  if (score <= 50) return 'bg-mixed-light';
  if (score <= 70) return 'bg-orange-100';
  return 'bg-ai-light';
}

/** Get classification badge color. */
export function getClassificationColor(label: string): string {
  switch (label) {
    case 'human':
      return 'bg-human-light text-human-dark';
    case 'ai':
      return 'bg-ai-light text-ai-dark';
    case 'mixed':
      return 'bg-mixed-light text-mixed-dark';
    case 'ai_paraphrased':
      return 'bg-paraphrased-light text-paraphrased-dark';
    default:
      return 'bg-gray-100 text-gray-800';
  }
}
