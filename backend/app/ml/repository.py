import json

from sqlalchemy.orm import Session

from app.models.analysis_task import AnalysisTask


class AnalysisTaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        dataset_id: int,
        task_name: str,
        analysis_type: str,
        algorithm: str,
        feature_columns: list[str],
        target_column: str | None,
        params: dict,
        metrics: dict,
    ) -> AnalysisTask:
        task = AnalysisTask(
            user_id=user_id,
            dataset_id=dataset_id,
            task_name=task_name,
            analysis_type=analysis_type,
            algorithm=algorithm,
            feature_columns=json.dumps(feature_columns, ensure_ascii=False),
            target_column=target_column,
            params_json=json.dumps(params, ensure_ascii=False),
            metrics_json=json.dumps(metrics, ensure_ascii=False),
        )
        self.db.add(task)
        self.db.flush()
        return task

    def list_tasks(self, user_id: int, dataset_id: int | None = None) -> list[AnalysisTask]:
        q = self.db.query(AnalysisTask).filter(AnalysisTask.user_id == user_id)
        if dataset_id is not None:
            q = q.filter(AnalysisTask.dataset_id == dataset_id)
        return q.order_by(AnalysisTask.created_at.desc()).all()

    def get_by_id(self, task_id: int, user_id: int) -> AnalysisTask | None:
        return (
            self.db.query(AnalysisTask)
            .filter(AnalysisTask.id == task_id, AnalysisTask.user_id == user_id)
            .first()
        )
