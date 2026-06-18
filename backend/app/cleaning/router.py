from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.cleaning.schemas import (
    CleaningPreviewRequest,
    CleaningRollbackRequest,
    CleaningRunRequest,
    TemplateCreateRequest,
)
from app.cleaning.service import CleaningService
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success

router = APIRouter(prefix="/api/cleaning", tags=["数据清洗"])


@router.post("/preview")
def preview_cleaning(
    body: CleaningPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).preview(current_user.id, body))


@router.post("/run")
def run_cleaning(
    body: CleaningRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).run(current_user.id, body))


@router.get("/versions/{dataset_id}")
def list_versions(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).list_versions(current_user.id, dataset_id))


@router.post("/rollback")
def rollback_version(
    body: CleaningRollbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).rollback(current_user.id, body))


@router.get("/tasks")
def list_tasks(
    dataset_id: int | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).list_tasks(current_user.id, dataset_id))


@router.get("/tasks/{task_id}")
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).get_task(task_id, current_user.id))


@router.get("/templates")
def list_templates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).list_templates(current_user.id))


@router.post("/templates")
def create_template(
    body: TemplateCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ops = [op.model_dump() for op in body.operations]
    return success(CleaningService(db).create_template(current_user.id, body.name, ops))


@router.post("/templates/{template_id}/apply")
def apply_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(CleaningService(db).apply_template(current_user.id, template_id))
