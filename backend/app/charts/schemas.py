from pydantic import BaseModel, Field


class ChartGenerateRequest(BaseModel):
    dataset_id: int
    chart_type: str = Field(default="bar")
    source: str = Field(default="processed", pattern="^(original|processed)$")
    group_column: str | None = None
    value_column: str | None = None
    x_column: str | None = None
    y_column: str | None = None
    agg: str = Field(default="sum", pattern="^(sum|mean|count|max|min|none)$")
    template_id: str | None = None
    time_grain: str | None = None
    title: str | None = None


class ChartSaveRequest(BaseModel):
    dataset_id: int
    chart_name: str
    chart_type: str
    config: dict = Field(default_factory=dict)
    chart_data: dict | None = None
