from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.ml.schemas import (
    MlClassificationRequest,
    MlClusteringRequest,
    MlDimensionRequest,
    MlRegressionRequest,
)
from app.ml.service import MlService
from app.models.user import User
from app.schemas.common import success

router = APIRouter(prefix="/api/ml", tags=["机器学习"])


@router.post("/clustering")
def run_clustering(
    body: MlClusteringRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).run_clustering(current_user.id, body))


@router.post("/classification")
def run_classification(
    body: MlClassificationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).run_classification(current_user.id, body))


@router.post("/regression")
def run_regression(
    body: MlRegressionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).run_regression(current_user.id, body))


@router.post("/dimension-reduction")
def run_dimension_reduction(
    body: MlDimensionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).run_dimension_reduction(current_user.id, body))


@router.get("/tasks")
def list_tasks(
    dataset_id: int | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).list_tasks(current_user.id, dataset_id))


@router.get("/tasks/{task_id}")
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(MlService(db).get_task(current_user.id, task_id))
