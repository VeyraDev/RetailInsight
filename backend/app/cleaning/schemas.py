from pydantic import BaseModel, Field


class CleaningOperation(BaseModel):
    type: str
    column: str | None = None
    method: str | None = None
    value: str | float | int | None = None
    threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    target_type: str | None = None


class CleaningRunRequest(BaseModel):
    dataset_id: int
    operations: list[CleaningOperation] = Field(min_length=1)
    task_name: str = "数据清洗"


class CleaningPreviewRequest(BaseModel):
    dataset_id: int
    operations: list[CleaningOperation] = Field(min_length=1)


class CleaningRollbackRequest(BaseModel):
    dataset_id: int
    version: int = Field(ge=1)


class TemplateCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    operations: list[CleaningOperation] = Field(min_length=1)
