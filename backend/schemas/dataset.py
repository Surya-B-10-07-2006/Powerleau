from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union

class ColumnMetadata(BaseModel):
    name: str
    physical_type: str  # integer, float, string, boolean, datetime, categorical, identifier
    semantic_role: str  # id, date, metric, monetary, percentage, count, dimension, category, status, target_candidate, feature_candidate
    null_count: int
    null_percentage: float
    unique_count: int
    unique_ratio: float
    sample_values: List[Any]
    statistics: Optional[Dict[str, Any]] = None  # min, max, mean, std, median, skewness for numeric; top categories for string

class DataQualityScore(BaseModel):
    overall_score: float  # 0 to 100
    completeness_score: float
    uniqueness_score: float
    validity_score: float
    consistency_score: float
    grade: str  # 'A', 'B', 'C', 'D', 'F'
    issues: List[Dict[str, Any]]
    recommendations: List[str]

class CleaningStepLog(BaseModel):
    step_name: str
    column: Optional[str] = None
    action_type: str  # missing_impute, drop_row, drop_column, outlier_treatment, type_coercion, text_clean
    before_stats: Dict[str, Any]
    after_stats: Dict[str, Any]
    description: str

class DatasetProfile(BaseModel):
    row_count: int
    column_count: int
    file_size_bytes: int
    file_format: str
    columns: List[ColumnMetadata]
    quality_score: DataQualityScore
    cleaning_lineage: List[CleaningStepLog]
    memory_usage_mb: float

class DatasetResponse(BaseModel):
    id: str
    filename: str
    file_format: str
    file_size: int
    created_at: str
    user_id: Optional[str] = None
    row_count: int
    column_count: int
    profile: Optional[DatasetProfile] = None
