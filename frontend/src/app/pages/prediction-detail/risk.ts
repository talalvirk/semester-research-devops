/** Presentation helpers for prediction results (pure, unit-tested). */

export type RiskBand = 'low' | 'moderate' | 'high';

export function riskBand(probability: number): RiskBand {
  if (probability >= 0.7) {
    return 'high';
  }
  if (probability >= 0.4) {
    return 'moderate';
  }
  return 'low';
}

/** Width (0-100 %) of a contribution bar, relative to the largest absolute delta. */
export function barWidth(delta: number, maxAbs: number): number {
  if (maxAbs <= 0) {
    return 0;
  }
  return Math.round((Math.abs(delta) / maxAbs) * 100);
}

/** Compass label for a direction the wind blows FROM (degrees clockwise from north). */
export function compass(degrees: number | null | undefined): string {
  if (degrees === null || degrees === undefined || Number.isNaN(degrees)) {
    return '—';
  }
  const names = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
  return names[Math.round((((degrees % 360) + 360) % 360) / 45) % 8];
}
