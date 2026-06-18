from pydantic import BaseModel, Field


class DatasetSummary(BaseModel):
    id: int
    dataset_name: str
    file_name: str
    file_type: str
    row_count: int
    column_count: int
    missing_count: int
    duplicate_count: int
    current_version: int
    has_processed: bool
    created_at: str

    model_config = {"from_attributes": True}


class ColumnInfo(BaseModel):
    id: int = 0
    column_name: str
    data_type: str
    missing_count: int
    missing_rate: float
    unique_count: int
    is_numeric: bool
    outlier_iqr: int = 0
    outlier_zscore: int = 0
    outlier_iforest: int = 0
    outlier_union: int = 0

    model_config = {"from_attributes": True}


class DatasetDetail(DatasetSummary):
    columns: list[ColumnInfo] = Field(default_factory=list)
    processed_path: str | None = None


class PreviewResponse(BaseModel):
    columns: list[str]
    rows: list[dict]
    page: int
    page_size: int
    total_rows: int
    total_pages: int
    source: str
