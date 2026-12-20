export interface User {
  id: number;
  email: string;
  name: string;
  created_at: string;
}

export interface AuthResponse {
  user: User;
  token: string;
  token_type: 'Bearer';
}

export interface FeatureDef {
  name: string;
  label: string;
  unit: string;
  group: string;
  min: number;
  max: number;
  default: number;
  nullable: boolean;
  integer: boolean;
}

export type FeatureValues = Record<string, number | null>;

export interface Building {
  id: string;
  longitude: number;
  latitude: number;
  features: FeatureValues;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface Contribution {
  feature: string;
  delta_vs_median: number;
}

export interface Verification {
  verified: boolean;
  observed_damage: 0 | 1 | null;
  is_correct: boolean | null;
  verified_at: string | null;
  observed_damage_class?: string | null;
}

export interface PredictionSummary {
  id: number;
  source: 'catalog' | 'manual';
  building_id: string | null;
  probability_damage: number;
  predicted_class: 0 | 1;
  predicted_label: string;
  model_version: string;
  verification: Verification;
  created_at: string;
}

export interface Prediction extends PredictionSummary {
  threshold: number | null;
  engineered_features: Record<'Wind_U' | 'Wind_V' | 'Wind_Slope_Alignment', number | null> | null;
  top_contributions: Contribution[];
  explanation_method: string | null;
  inputs: FeatureValues;
  disclaimer: string;
}

export interface StatsBlock {
  total: number;
  verified: number;
  correct: number;
  accuracy: number | null;
  true_positive: number;
  true_negative: number;
  false_positive: number;
  false_negative: number;
  by_source: Record<string, { verified: number; correct: number }>;
}

export interface Stats {
  user: StatsBlock;
  global: StatsBlock;
}

export interface Health {
  status: 'ok' | 'degraded';
  version: string;
  checks: Record<string, { status: string; [k: string]: unknown }>;
}

export interface ApiError {
  error: string;
  details?: Record<string, string>;
}

/** Group features by their schema group, keeping schema order. */
export function groupFeatures(schema: FeatureDef[]): { group: string; features: FeatureDef[] }[] {
  const groups: { group: string; features: FeatureDef[] }[] = [];
  for (const f of schema) {
    let g = groups.find((x) => x.group === f.group);
    if (!g) {
      g = { group: f.group, features: [] };
      groups.push(g);
    }
    g.features.push(f);
  }
  return groups;
}

/** Turn an HttpErrorResponse body into a readable message. */
export function errorMessage(err: unknown): string {
  const e = err as { error?: Partial<ApiError>; status?: number; message?: string };
  if (e?.error && typeof e.error === 'object' && e.error.error) {
    const details = e.error.details
      ? ' ' + Object.entries(e.error.details).map(([k, v]) => `${k}: ${v}`).join('; ')
      : '';
    return e.error.error + details;
  }
  if (e?.status === 0) {
    return 'Cannot reach the server.';
  }
  return e?.message ?? 'Unexpected error.';
}
