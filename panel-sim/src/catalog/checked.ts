import data from './checked.json';

/**
 * What the check of December 2026 found for each part, against its maker's drawing and data sheet.
 * `was` is a plain comparison of the part before and after, so it can only list changes that were really made.
 */
export interface Checked {
  /** How many values were compared and agreed. */ n?: number;
  /** Those values, or for a replaced part the words of its sheet. */ ok?: string[];
  /** What changed. */ was?: string[];
  /** What the sheet leaves unsaid or unclear, so the figure used is a judgement. */ open?: string[];
}
export const CHECKED = data as Record<string, Checked>;
