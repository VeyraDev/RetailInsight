from pydantic import BaseModel, Field


class QualityCheckRequest(BaseModel):
    dataset_id: int
    source: str = "original"


class ColumnIssue(BaseModel):
    column_name: str
    missing_count: int
    missing_rate: float
    is_numeric: bool
    outlier_iqr: int
    outlier_zscore: int
    outlier_iforest: int = 0
    outlier_union: int


class QualityReport(BaseModel):
    dataset_id: int
    source: str
    quality_score: float
    row_count: int
    column_count: int
    missing_count: int
    duplicate_count: int
    outlier_count: int
    missing_rate: float
    duplicate_rate: float
    outlier_rate: float
    column_issues: list[ColumnIssue]
    suggestions: list[str] = Field(default_factory=list)
