from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.charts.schemas import ChartGenerateRequest, ChartSaveRequest
from app.charts.service import ChartService
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success

router = APIRouter(prefix="/api/charts", tags=["可视化"])


@router.get("/templates")
def list_templates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(ChartService(db).list_templates())


@router.post("/generate")
def generate_chart(
    body: ChartGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(ChartService(db).generate(current_user.id, body))


@router.post("/save")
def save_chart(
    body: ChartSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(ChartService(db).save(current_user.id, body))


@router.get("")
def list_charts(
    dataset_id: int | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(ChartService(db).list_charts(current_user.id, dataset_id))


@router.get("/{chart_id}")
def get_chart(
    chart_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(ChartService(db).get_chart(current_user.id, chart_id))


@router.delete("/{chart_id}")
def delete_chart(
    chart_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ChartService(db).delete_chart(current_user.id, chart_id)
    return success(None, msg="已删除")
