from pydantic import BaseModel, Field


class MlClusteringRequest(BaseModel):
    dataset_id: int
    source: str = Field(default="processed", pattern="^(original|processed)$")
    feature_columns: list[str] | None = None
    algorithms: list[str] | None = Field(default=None, description="kmeans, dbscan")
    params: dict = Field(default_factory=dict)


class MlClassificationRequest(BaseModel):
    dataset_id: int
    source: str = Field(default="processed", pattern="^(original|processed)$")
    target_column: str = "Profit"
    feature_columns: list[str] | None = None
    algorithms: list[str] | None = Field(default=None, description="logistic_regression, random_forest")


class MlRegressionRequest(BaseModel):
    dataset_id: int
    source: str = Field(default="processed", pattern="^(original|processed)$")
    target_column: str = "Sales"
    feature_columns: list[str] | None = None
    algorithms: list[str] | None = Field(default=None, description="linear_regression, random_forest")


class MlDimensionRequest(BaseModel):
    dataset_id: int
    source: str = Field(default="processed", pattern="^(original|processed)$")
    feature_columns: list[str] | None = None
