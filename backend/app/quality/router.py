from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.quality.schemas import QualityCheckRequest
from app.quality.service import QualityService
from app.schemas.common import success

router = APIRouter(prefix="/api/quality", tags=["数据质量"])


@router.get("/{dataset_id}")
def get_quality(
    dataset_id: int,
    source: str = Query("original"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = QualityService(db).get_report(dataset_id, current_user.id, source)
    return success(result)


@router.post("/check")
def check_quality(
    body: QualityCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = QualityService(db).check_and_save(body.dataset_id, current_user.id, body.source)
    return success(result)
