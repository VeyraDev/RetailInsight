import json

from sqlalchemy.orm import Session, joinedload

from app.models.cleaning_rule import CleaningRule
from app.models.cleaning_task import CleaningTask


class CleaningRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, task: CleaningTask, operations: list[dict] | None = None) -> CleaningTask:
        self.db.add(task)
        self.db.flush()
        for i, op in enumerate(operations or []):
            extra = {
                k: op[k]
                for k in ("value", "threshold", "target_type")
                if op.get(k) is not None
            }
            self.db.add(
                CleaningRule(
                    task_id=task.id,
                    rule_type=op.get("type", ""),
                    target_column=op.get("column") or "",
                    method=op.get("method") or "",
                    params_json=json.dumps(extra),
                    order_index=i,
                )
            )
        self.db.commit()
        self.db.refresh(task)
        return task

    def get_by_id(self, task_id: int, user_id: int) -> CleaningTask | None:
        return (
            self.db.query(CleaningTask)
            .options(joinedload(CleaningTask.rules))
            .filter(CleaningTask.id == task_id, CleaningTask.user_id == user_id)
            .first()
        )

    def list_by_user(self, user_id: int, dataset_id: int | None = None) -> list[CleaningTask]:
        q = (
            self.db.query(CleaningTask)
            .options(joinedload(CleaningTask.rules))
            .filter(CleaningTask.user_id == user_id)
        )
        if dataset_id is not None:
            q = q.filter(CleaningTask.dataset_id == dataset_id)
        return q.order_by(CleaningTask.created_at.desc()).all()
