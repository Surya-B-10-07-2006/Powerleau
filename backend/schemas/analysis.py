from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union

class EvidenceItem(BaseModel):
    id: str
    metric_name: str
    source_columns: List[str]
    calculation_formula: str
    aggregation_method: str
    filter_applied: Optional[str] = "None"
    sample_values: List[Any]
    calculated_value: Any
    confidence_score: float
    verification_status: str
    verification_notes: str
    timestamp: str
    external_source: Optional[str] = None
    external_url: Optional[str] = None

class KPICard(BaseModel):
    id: str
    title: str
    value: Union[float, int, str]
    formatted_value: str
    change_rate: Optional[float] = None
    change_direction: Optional[str] = None
    time_frame: Optional[str] = None
    source_column: str
    aggregation: str
    description: str
    evidence_id: str
    percentile_25: Optional[float] = None
    percentile_75: Optional[float] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    std_dev: Optional[float] = None
    record_count: Optional[int] = None

class TrendPoint(BaseModel):
    timestamp: str
    value: float
    dimension: Optional[str] = None

class CorrelationEntry(BaseModel):
    feature_a: str
    feature_b: str
    coefficient: float
    method: str
    p_value: float
    strength: str
    evidence_id: str

class DiagnosticDriver(BaseModel):
    driver_name: str
    target_metric: str
    impact_score: float
    variance_explained_pct: float
    direction: str
    narrative: str
    evidence_id: str
    group_means: Optional[Dict[str, float]] = None
    group_counts: Optional[Dict[str, int]] = None

class DataAnalystResult(BaseModel):
    status: str
    executive_summary: str
    descriptive_findings: List[str] = []
    diagnostic_findings: List[str] = []
    kpi_cards: List[KPICard]
    trends: Dict[str, Any]
    all_trends: List[Dict[str, Any]] = []
    distributions: Dict[str, Any]
    all_distributions: List[Dict[str, Any]] = []
    rankings: Dict[str, Any]
    all_rankings: List[Dict[str, Any]] = []
    pie_charts: List[Dict[str, Any]] = []
    area_charts: List[Dict[str, Any]] = []
    heatmap: Optional[Dict[str, Any]] = None
    box_plots: List[Dict[str, Any]] = []
    scatter_plots: List[Dict[str, Any]] = []
    pareto_charts: List[Dict[str, Any]] = []
    waterfall_charts: List[Dict[str, Any]] = []
    segment_comparison: List[Dict[str, Any]] = []
    correlations: List[CorrelationEntry]
    correlation_matrix: Optional[Dict[str, Any]] = None
    diagnostic_drivers: List[DiagnosticDriver]
    anomalies: List[Dict[str, Any]]
    anomaly_details: List[Dict[str, Any]] = []
    segment_variances: List[Dict[str, Any]]
    business_insights: List[Dict[str, Any]]
    visualizations: List[Dict[str, Any]] = []
    analysis_evidence: List[Dict[str, Any]] = []
    unsupported_analyses: List[Dict[str, str]] = []
    reason_if_skipped: Optional[str] = None

class MLModelBenchmark(BaseModel):
    model_name: str
    metrics: Dict[str, float]
    is_best: bool
    training_time_seconds: float
    hyperparameters: Dict[str, Any]

class FeatureImportanceItem(BaseModel):
    feature_name: str
    importance: float
    direction: Optional[str] = None
    shap_mean_value: Optional[float] = None

class PrescriptiveAction(BaseModel):
    id: str
    title: str
    category: str
    action_description: str
    target_metric: str
    expected_impact: str
    expected_delta_pct: float
    implementation_cost: str
    risk_level: str
    confidence: float
    supporting_evidence_ids: List[str]
    priority: Optional[str] = None
    timeframe: Optional[str] = None
    kpi_impact: Optional[Dict[str, Any]] = None
    # Groq-enriched decision intelligence fields (populated at runtime from ML results)
    groq_finding: Optional[str] = None
    groq_evidence: Optional[str] = None
    groq_business_impact: Optional[str] = None
    groq_recommended_action: Optional[str] = None
    groq_expected_outcome: Optional[str] = None
    groq_risk_tradeoff: Optional[str] = None
    groq_time_horizon: Optional[str] = None
    groq_supporting_metrics: Optional[str] = None
    groq_confidence_rationale: Optional[str] = None

class WhatIfScenario(BaseModel):
    scenario_id: str
    title: str
    driver_variable: str
    simulated_delta_pct: float
    predicted_target_effect: float
    predicted_target_effect_pct: float
    baseline_value: Optional[float] = None
    scenario_value: Optional[float] = None

class DataScienceResult(BaseModel):
    status: str
    problem_type: str
    dataset_understanding: Dict[str, Any] = {}
    target_variable: Optional[str] = None
    feature_variables: List[str]
    best_model_name: Optional[str] = None
    model_benchmarks: List[MLModelBenchmark]
    evaluation_metrics: Dict[str, Any]
    confusion_matrix: Optional[Dict[str, Any]] = None
    roc_curve: Optional[Dict[str, Any]] = None
    pr_curve: Optional[Dict[str, Any]] = None
    residuals: Optional[Dict[str, Any]] = None
    actual_vs_predicted: Optional[Dict[str, Any]] = None
    prediction_intervals: Optional[Dict[str, Any]] = None
    forecast: Optional[Dict[str, Any]] = None
    feature_importances: List[FeatureImportanceItem]
    shap_summary: Optional[Dict[str, Any]] = None
    model_diagnostics: Dict[str, Any]
    prescriptive_actions: List[PrescriptiveAction]
    what_if_scenarios: List[WhatIfScenario]
    decision_matrix: Optional[Dict[str, Any]] = None
    sensitivity_analysis: Optional[Dict[str, Any]] = None
    resource_allocation: Optional[Dict[str, Any]] = None
    predictive_findings: List[str] = []
    prescriptive_findings: List[str] = []
    visualizations: List[Dict[str, Any]] = []
    model_limitations: List[str] = []
    analysis_evidence: List[Dict[str, Any]] = []
    unsupported_analyses: List[Dict[str, str]] = []
    reason_if_not_applicable: Optional[str] = None

class IntelligencePayload(BaseModel):
    run_id: str
    dataset_id: str
    dataset_name: str
    created_at: str
    execution_status: str
    stage: str
    data_quality_score: float
    data_quality_grade: str
    data_analyst: DataAnalystResult
    data_science: DataScienceResult
    evidence_registry: Dict[str, EvidenceItem]
    web_intelligence: Optional[List[Dict[str, Any]]] = None
    narrative: Dict[str, Any]
