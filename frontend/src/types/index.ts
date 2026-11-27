export type ThemeMode = 'light' | 'dark' | 'system';

type JsonPrimitive = string | number | boolean | null;
type JsonRecord = Record<string, JsonPrimitive>;

export interface User {
  id: string;
  email: string;
  name: string;
  avatar?: string;
  created_at: string;
  settings?: {
    theme?: ThemeMode;
    [key: string]: string | ThemeMode | undefined;
  };
}

export interface AuthCookieResponse {
  csrf_token: string;
  user: User;
}

export interface ColumnMetadata {
  name: string;
  physical_type: string;
  semantic_role: string;
  null_count: number;
  null_percentage: number;
  unique_count: number;
  unique_ratio: number;
  sample_values: JsonPrimitive[];
  statistics?: {
    min?: number;
    max?: number;
    mean?: number;
    median?: number;
    std?: number;
    q25?: number;
    q75?: number;
    top_categories?: Record<string, number>;
  };
}

export interface DataQualityScore {
  overall_score: number;
  completeness_score: number;
  uniqueness_score: number;
  validity_score: number;
  consistency_score: number;
  grade: string;
  issues: Array<{ type: string; column?: string; description: string }>;
  recommendations: string[];
}

export interface CleaningStepLog {
  step_name: string;
  column?: string;
  action_type: string;
  before_stats: JsonRecord;
  after_stats: JsonRecord;
  description: string;
}

export interface DatasetItem {
  id: string;
  filename: string;
  file_format: string;
  file_size: number;
  raw_rows: number;
  raw_cols: number;
  cleaned_rows: number;
  cleaned_cols: number;
  columns: ColumnMetadata[];
  quality_score: DataQualityScore;
  cleaning_lineage: CleaningStepLog[];
  preview_rows?: JsonRecord[];
  created_at?: string;
}

export interface EvidenceItem {
  id: string;
  metric_name: string;
  source_columns: string[];
  calculation_formula: string;
  aggregation_method: string;
  filter_applied: string;
  sample_values: JsonPrimitive[];
  calculated_value: JsonPrimitive | JsonRecord;
  confidence_score: number;
  verification_status: string;
  verification_notes: string;
  timestamp: string;
  external_source?: string;
  external_url?: string;
}

export interface KPICardData {
  id: string;
  title: string;
  value: number | string;
  formatted_value: string;
  change_rate?: number;
  change_direction?: 'up' | 'down' | 'flat';
  time_frame?: string;
  source_column: string;
  aggregation: string;
  description: string;
  evidence_id: string;
}

export interface CorrelationEntry {
  feature_a: string;
  feature_b: string;
  coefficient: number;
  method: string;
  p_value: number;
  strength: string;
  evidence_id: string;
}

export interface DiagnosticDriver {
  driver_name: string;
  target_metric: string;
  impact_score: number;
  variance_explained_pct: number;
  direction: string;
  narrative: string;
  evidence_id: string;
}

export interface DataAnalystResult {
  status: 'completed' | 'partial' | 'skipped';
  executive_summary: string;
  kpi_cards: KPICardData[];
  trends: {
    has_temporal_axis?: boolean;
    x_axis?: string;
    y_axis?: string;
    data_points?: Array<{ date?: string; index?: number; value: number }>;
  };
  distributions: Record<string, {
    bins: Array<{ range: string; count: number; midpoint: number }>;
    summary: { mean: number; median: number; std: number };
  }>;
  rankings: {
    dimension?: string;
    metric?: string;
    items?: Array<{ category: string; value: number }>;
  };
  correlations: CorrelationEntry[];
  diagnostic_drivers: DiagnosticDriver[];
  anomalies: JsonRecord[];
  segment_variances: JsonRecord[];
  business_insights: Array<{
    type: string;
    title: string;
    description: string;
    evidence_id: string;
  }>;
  visualizations?: AnalystVisualization[];
  all_trends?: JsonRecord[];
  all_distributions?: JsonRecord[];
  all_rankings?: JsonRecord[];
  pie_charts?: JsonRecord[];
  area_charts?: JsonRecord[];
  heatmap?: JsonRecord;
  box_plots?: JsonRecord[];
  scatter_plots?: JsonRecord[];
  pareto_charts?: JsonRecord[];
  waterfall_charts?: JsonRecord[];
  segment_comparison?: JsonRecord[];
  anomaly_details?: JsonRecord[];
  analysis_evidence?: JsonRecord[];
  unsupported_analyses?: Array<{ analysis: string; reason: string }>;
  reason_if_skipped?: string;
}

export interface AnalystVisualization {
  chart_type: string;
  title: string;
  purpose?: string;
  source_columns?: string[];
  calculation?: string;
  data_source?: string;
  validation_status?: string;
  evidence_id?: string;
  diagnostic_role?: string;
  [key: string]: JsonPrimitive | string[] | undefined;
}

export interface MLModelBenchmark {
  model_name: string;
  metrics: Record<string, number>;
  is_best: boolean;
  training_time_seconds: number;
  hyperparameters: JsonRecord;
}

export interface FeatureImportanceItem {
  feature_name: string;
  importance: number;
  direction?: string;
  shap_mean_value?: number;
}

export interface PrescriptiveAction {
  id: string;
  title: string;
  category: string;
  action_description: string;
  target_metric: string;
  expected_impact: string;
  expected_delta_pct: number;
  implementation_cost: string;
  risk_level: string;
  confidence: number;
  supporting_evidence_ids: string[];
  priority?: string;
  timeframe?: string;
  kpi_impact?: JsonRecord;
  groq_finding?: string;
  groq_evidence?: string;
  groq_business_impact?: string;
  groq_recommended_action?: string;
  groq_expected_outcome?: string;
  groq_risk_tradeoff?: string;
  groq_time_horizon?: string;
  groq_supporting_metrics?: string;
  groq_confidence_rationale?: string;
}

export interface WhatIfScenario {
  scenario_id: string;
  title: string;
  driver_variable: string;
  simulated_delta_pct: number;
  predicted_target_effect: number;
  predicted_target_effect_pct: number;
}

export interface DataScienceResult {
  status: 'completed' | 'partial' | 'not_applicable';
  problem_type: string;
  dataset_understanding?: JsonRecord;
  target_variable?: string;
  feature_variables: string[];
  best_model_name?: string;
  model_benchmarks: MLModelBenchmark[];
  evaluation_metrics: Record<string, number>;
  confusion_matrix?: {
    labels: string[];
    matrix: number[][];
  };
  residuals?: {
    actual_sample: number[];
    predicted_sample: number[];
    residual_sample: number[];
  };
  feature_importances: FeatureImportanceItem[];
  model_diagnostics: {
    overfitting_risk?: string;
    leakage_risk?: string;
    class_imbalance?: string;
    checks?: Array<{ type: string; severity: string; message: string }>;
  };
  prescriptive_actions: PrescriptiveAction[];
  what_if_scenarios: WhatIfScenario[];
  predictive_findings?: string[];
  prescriptive_findings?: string[];
  visualizations?: AnalystVisualization[];
  model_limitations?: string[];
  unsupported_analyses?: Array<{ analysis: string; reason: string }>;
  reason_if_not_applicable?: string;
}

export interface IntelligencePayload {
  run_id: string;
  dataset_id: string;
  dataset_name: string;
  created_at: string;
  execution_status: string;
  stage: string;
  data_quality_score: number;
  data_quality_grade: string;
  data_analyst: DataAnalystResult;
  data_science: DataScienceResult;
  evidence_registry: Record<string, EvidenceItem>;
  web_intelligence?: Array<{
    title: string;
    url: string;
    content: string;
    score?: number;
  }>;
  narrative: {
    executive_headline: string;
    operational_overview: string;
    diagnostic_explanation: string;
    predictive_outlook?: string;
    strategic_outlook?: string;
    strategic_recommendations?: string;
    top_insights?: string[];
  };
}
