from pydantic import BaseModel, Field


class DatasetSourceRequest(BaseModel):
    dataset_id: int
    source: str = "processed"


class GroupByRequest(DatasetSourceRequest):
    group_column: str
    value_column: str
    agg: str = "sum"


class FrequencyRequest(DatasetSourceRequest):
    column: str
    top_n: int = Field(default=20, ge=1, le=100)


class CorrelationRequest(DatasetSourceRequest):
    columns: list[str] | None = None
    max_columns: int = Field(default=15, ge=2, le=30)


class PivotRequest(DatasetSourceRequest):
    index: str
    columns: str
    values: str
    aggfunc: str = "sum"
