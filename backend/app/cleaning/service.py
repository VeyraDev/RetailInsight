import json
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.cleaning.operations import apply_operations, operation_to_label
from app.cleaning.pipeline import list_version_files, next_version, version_file_path
from app.cleaning.repository import CleaningRepository
from app.cleaning.schemas import CleaningPreviewRequest, CleaningRollbackRequest, CleaningRunRequest
from app.cleaning.templates import TemplateRepository
from app.core.config import get_settings
from app.datasets.inference import dataset_stats, infer_column_types
from app.datasets.loader import load_dataframe, save_dataframe
from app.datasets.repository import DatasetRepository
from app.logs.service import LogService
from app.models.cleaning_task import CleaningTask
from app.quality.scorer import compute_quality_report


class CleaningService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CleaningRepository(db)
        self.template_repo = TemplateRepository(db)
        self.dataset_repo = DatasetRepository(db)
        self.log_service = LogService(db)
        self.settings = get_settings()

    def _rules_to_operations(self, task: CleaningTask) -> list[dict]:
        rules = sorted(task.rules, key=lambda r: r.order_index)
        ops: list[dict] = []
        for r in rules:
            op: dict = {
                "type": r.rule_type,
                "column": r.target_column or None,
                "method": r.method or None,
            }
            try:
                extra = json.loads(r.params_json or "{}")
            except json.JSONDecodeError:
                extra = {}
            op.update(extra)
            ops.append(op)
        return ops

    def _stats_snapshot(self, stats: dict, quality: float | None = None) -> dict:
        snap = {
            "rows": stats["row_count"],
            "missing": stats["missing_count"],
            "duplicates": stats["duplicate_count"],
        }
        if quality is not None:
            snap["quality_score"] = quality
        return snap

    def _task_dict(self, task: CleaningTask) -> dict:
        ops = self._rules_to_operations(task)
        return {
            "id": task.id,
            "dataset_id": task.dataset_id,
            "task_name": task.task_name,
            "status": task.status,
            "version": task.version,
            "before_rows": task.before_rows,
            "after_rows": task.after_rows,
            "before_missing": task.before_missing,
            "after_missing": task.after_missing,
            "before_quality": task.before_quality,
            "after_quality": task.after_quality,
            "result_path": task.result_path,
            "created_at": task.created_at.isoformat() if task.created_at else "",
            "operations": ops,
            "operation_labels": [operation_to_label(op) for op in ops],
        }

    def _processed_dir(self, user_id: int, dataset_id: int) -> Path:
        return self.settings.resolve_path(self.settings.PROCESSED_DIR) / str(user_id) / str(dataset_id)

    def _input_df(self, ds):
        if ds.current_version > 0 and ds.processed_path:
            return load_dataframe(ds, "processed")
        return load_dataframe(ds, "original")

    def preview(self, user_id: int, body: CleaningPreviewRequest) -> dict:
        ds = self.dataset_repo.get_by_id(body.dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        original_df = load_dataframe(ds, "original")
        df = self._input_df(ds)
        before_report = compute_quality_report(df)
        try:
            ops = [op.model_dump(exclude_none=True) for op in body.operations]
            cleaned = apply_operations(df, ops)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        after_report = compute_quality_report(cleaned)
        original_quality = ds.quality_score if ds.quality_score is not None else compute_quality_report(original_df)["quality_score"]
        return {
            "before_run": self._stats_snapshot(dataset_stats(df), before_report["quality_score"]),
            "after_run": self._stats_snapshot(dataset_stats(cleaned), after_report["quality_score"]),
            "original": self._stats_snapshot(dataset_stats(original_df), original_quality),
            "operation_labels": [operation_to_label(op) for op in ops],
        }

    def run(self, user_id: int, body: CleaningRunRequest) -> dict:
        ds = self.dataset_repo.get_by_id(body.dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")

        original_df = load_dataframe(ds, "original")
        original_stats = dataset_stats(original_df)
        original_quality = ds.quality_score if ds.quality_score is not None else compute_quality_report(original_df)["quality_score"]

        input_source = "processed" if ds.current_version > 0 else "original"
        df = self._input_df(ds)
        before_stats = dataset_stats(df)
        before_quality = compute_quality_report(df)["quality_score"]

        try:
            ops = [op.model_dump(exclude_none=True) for op in body.operations]
            cleaned = apply_operations(df, ops)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

        after_stats = dataset_stats(cleaned)
        after_quality = compute_quality_report(cleaned)["quality_score"]

        new_version = next_version(ds.current_version)
        processed_dir = self._processed_dir(user_id, ds.id)
        processed_path = version_file_path(processed_dir, new_version)
        save_dataframe(cleaned, processed_path)

        ds.processed_path = str(processed_path)
        ds.current_version = new_version
        ds.row_count = after_stats["row_count"]
        ds.missing_count = after_stats["missing_count"]
        ds.duplicate_count = after_stats["duplicate_count"]
        ds.quality_score = after_quality
        self.dataset_repo.refresh_columns(ds.id, infer_column_types(cleaned))
        self.dataset_repo.update(ds)

        task = CleaningTask(
            user_id=user_id,
            dataset_id=ds.id,
            task_name=body.task_name,
            status="completed",
            version=new_version,
            before_rows=before_stats["row_count"],
            after_rows=after_stats["row_count"],
            before_missing=before_stats["missing_count"],
            after_missing=after_stats["missing_count"],
            before_quality=before_quality,
            after_quality=after_quality,
            result_path=str(processed_path),
        )
        created = self.repo.create(task, ops)
        self.log_service.log_action(
            user_id,
            "clean",
            "dataset",
            ds.id,
            f"清洗 v{new_version}：{'; '.join(operation_to_label(op) for op in ops)}",
        )

        result = self._task_dict(created)
        result["input_source"] = input_source
        result["comparison"] = {
            "original": self._stats_snapshot(original_stats, original_quality),
            "before_run": self._stats_snapshot(before_stats, before_quality),
            "after_run": self._stats_snapshot(after_stats, after_quality),
            "before_rows": before_stats["row_count"],
            "after_rows": after_stats["row_count"],
            "before_missing": before_stats["missing_count"],
            "after_missing": after_stats["missing_count"],
            "before_duplicates": before_stats["duplicate_count"],
            "after_duplicates": after_stats["duplicate_count"],
            "before_quality": before_quality,
            "after_quality": after_quality,
        }
        return result

    def list_versions(self, user_id: int, dataset_id: int) -> list[dict]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        tasks = self.repo.list_by_user(user_id, dataset_id)
        versions: list[dict] = []
        seen: set[int] = set()
        for t in tasks:
            if t.version in seen:
                continue
            seen.add(t.version)
            versions.append(
                {
                    "version": t.version,
                    "row_count": t.after_rows,
                    "quality_score": t.after_quality,
                    "created_at": t.created_at.isoformat() if t.created_at else "",
                    "operation_labels": [operation_to_label(op) for op in self._rules_to_operations(t)],
                    "is_current": t.version == ds.current_version,
                }
            )
        versions.sort(key=lambda x: x["version"])
        return versions

    def rollback(self, user_id: int, body: CleaningRollbackRequest) -> dict:
        ds = self.dataset_repo.get_by_id(body.dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        path = version_file_path(self._processed_dir(user_id, ds.id), body.version)
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"版本 v{body.version} 不存在")
        ds.processed_path = str(path)
        ds.current_version = body.version
        df = load_dataframe(ds, "processed")
        stats = dataset_stats(df)
        report = compute_quality_report(df)
        ds.row_count = stats["row_count"]
        ds.missing_count = stats["missing_count"]
        ds.duplicate_count = stats["duplicate_count"]
        ds.quality_score = report["quality_score"]
        self.dataset_repo.refresh_columns(ds.id, infer_column_types(df))
        self.dataset_repo.update(ds)
        self.log_service.log_action(
            user_id, "rollback", "dataset", ds.id, f"回滚到清洗版本 v{body.version}"
        )
        return {
            "dataset_id": ds.id,
            "current_version": ds.current_version,
            "quality_score": ds.quality_score,
            "row_count": ds.row_count,
        }

    def list_tasks(self, user_id: int, dataset_id: int | None = None) -> list[dict]:
        return [self._task_dict(t) for t in self.repo.list_by_user(user_id, dataset_id)]

    def get_task(self, task_id: int, user_id: int) -> dict:
        task = self.repo.get_by_id(task_id, user_id)
        if task is None:
            raise HTTPException(status_code=404, detail="清洗任务不存在")
        return self._task_dict(task)

    def list_templates(self, user_id: int) -> list[dict]:
        return [
            {
                "id": t.id,
                "name": t.name,
                "operations": json.loads(t.operations_json),
                "created_at": t.created_at.isoformat() if t.created_at else "",
            }
            for t in self.template_repo.list_by_user(user_id)
        ]

    def create_template(self, user_id: int, name: str, operations: list[dict]) -> dict:
        tpl = self.template_repo.create(user_id, name, operations)
        return {
            "id": tpl.id,
            "name": tpl.name,
            "operations": operations,
            "created_at": tpl.created_at.isoformat() if tpl.created_at else "",
        }

    def apply_template(self, user_id: int, template_id: int) -> dict:
        tpl = self.template_repo.get_by_id(template_id, user_id)
        if tpl is None:
            raise HTTPException(status_code=404, detail="模板不存在")
        ops = json.loads(tpl.operations_json)
        return {"id": tpl.id, "name": tpl.name, "operations": ops}
