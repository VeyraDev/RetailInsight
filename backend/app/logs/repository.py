from datetime import datetime

from sqlalchemy.orm import Session

from app.models.operation_log import OperationLog


class LogRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, log: OperationLog) -> OperationLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_logs(
        self,
        user_id: int,
        action_type: str | None = None,
        dataset_id: int | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int = 100,
    ) -> list[OperationLog]:
        q = self.db.query(OperationLog).filter(OperationLog.user_id == user_id)
        if action_type:
            q = q.filter(OperationLog.action_type == action_type)
        if dataset_id is not None:
            q = q.filter(OperationLog.target_type == "dataset", OperationLog.target_id == dataset_id)
        if date_from:
            q = q.filter(OperationLog.created_at >= date_from)
        if date_to:
            q = q.filter(OperationLog.created_at <= date_to)
        return q.order_by(OperationLog.created_at.desc()).limit(limit).all()
