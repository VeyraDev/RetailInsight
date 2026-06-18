from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.logs.service import LogService
from app.models.user import User
from app.schemas.common import success

router = APIRouter(prefix="/api/logs", tags=["操作日志"])


@router.get("")
def list_logs(
    action_type: str | None = Query(None),
    dataset_id: int | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = LogService(db).list_logs(
        current_user.id, action_type, dataset_id, date_from, date_to
    )
    return success(result)
