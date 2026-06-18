from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.common import success
from app.statistics.schemas import (
    CorrelationRequest,
    DatasetSourceRequest,
    FrequencyRequest,
    GroupByRequest,
    PivotRequest,
)
from app.statistics.service import StatisticsService

router = APIRouter(prefix="/api/statistics", tags=["统计分析"])


@router.post("/describe")
def describe(body: DatasetSourceRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(StatisticsService(db).describe(body, current_user.id))


@router.post("/frequency")
def frequency(body: FrequencyRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(StatisticsService(db).frequency(body, current_user.id))


@router.post("/groupby")
def groupby(body: GroupByRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(StatisticsService(db).groupby(body, current_user.id))


@router.post("/correlation")
def correlation(body: CorrelationRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(StatisticsService(db).correlation(body, current_user.id))


@router.post("/pivot")
def pivot(body: PivotRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(StatisticsService(db).pivot(body, current_user.id))
