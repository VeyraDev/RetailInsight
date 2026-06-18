from datetime import datetime

from sqlalchemy.orm import Session

from app.logs.repository import LogRepository
from app.models.operation_log import OperationLog


class LogService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = LogRepository(db)

    def log_action(
        self,
        user_id: int,
        action_type: str,
        target_type: str,
        target_id: int | None,
        description: str,
    ) -> None:
        self.repo.create(
            OperationLog(
                user_id=user_id,
                action_type=action_type,
                target_type=target_type,
                target_id=target_id,
                description=description,
            )
        )

    def list_logs(
        self,
        user_id: int,
        action_type: str | None = None,
        dataset_id: int | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict]:
        rows = self.repo.list_logs(user_id, action_type, dataset_id, date_from, date_to)
        return [
            {
                "id": r.id,
                "action_type": r.action_type,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "description": r.description,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rows
        ]
