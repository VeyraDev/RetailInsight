import shutil
import uuid
from pathlib import Path

import pandas as pd
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.datasets.inference import attach_outlier_stats, dataset_stats, infer_column_types
from app.datasets.loader import dataframe_to_records, load_dataframe, read_csv_file
from app.datasets.repository import DatasetRepository
from app.logs.service import LogService
from app.quality.scorer import compute_quality_report
from app.datasets.schemas import ColumnInfo, DatasetDetail, DatasetSummary, PreviewResponse
from app.models.dataset import Dataset

ALLOWED_EXT = {".csv", ".xlsx", ".xls"}


class DatasetService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DatasetRepository(db)
        self.settings = get_settings()
        self.log_service = LogService(db)

    def _to_summary(self, ds: Dataset) -> dict:
        original_missing = not Path(ds.file_path).exists()
        processed_missing = bool(ds.processed_path) and not Path(ds.processed_path).exists()
        return {
            "id": ds.id,
            "dataset_name": ds.dataset_name,
            "file_name": ds.file_name,
            "file_type": ds.file_type,
            "row_count": ds.row_count,
            "column_count": ds.column_count,
            "missing_count": ds.missing_count,
            "duplicate_count": ds.duplicate_count,
            "quality_score": ds.quality_score,
            "current_version": ds.current_version,
            "has_processed": bool(ds.processed_path) and not processed_missing,
            "file_missing": original_missing,
            "processed_missing": processed_missing,
            "created_at": ds.created_at.isoformat() if ds.created_at else "",
        }

    def _get_owned(self, dataset_id: int, user_id: int) -> Dataset:
        ds = self.repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="数据集不存在")
        return ds

    async def upload(self, user_id: int, file: UploadFile, dataset_name: str | None) -> dict:
        if not file.filename:
            raise HTTPException(status_code=400, detail="未选择文件")
        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXT:
            raise HTTPException(status_code=400, detail="仅支持 CSV 或 Excel 文件")

        content = await file.read()
        max_bytes = self.settings.MAX_UPLOAD_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(status_code=400, detail=f"文件大小不能超过 {self.settings.MAX_UPLOAD_MB}MB")

        temp_id = uuid.uuid4().hex[:8]
        upload_root = self.settings.resolve_path(self.settings.UPLOAD_DIR) / str(user_id) / temp_id
        upload_root.mkdir(parents=True, exist_ok=True)
        save_name = f"original{ext}"
        save_path = upload_root / save_name
        save_path.write_bytes(content)

        try:
            if ext == ".csv":
                df = read_csv_file(save_path)
            else:
                df = pd.read_excel(save_path)
        except Exception as e:
            shutil.rmtree(upload_root, ignore_errors=True)
            raise HTTPException(status_code=400, detail=f"文件解析失败: {e}") from e

        stats = dataset_stats(df)
        col_meta = infer_column_types(df)
        quality_report = compute_quality_report(df)
        name = dataset_name or Path(file.filename).stem

        dataset = Dataset(
            user_id=user_id,
            dataset_name=name,
            file_name=file.filename,
            file_type=ext.lstrip("."),
            file_path=str(save_path),
            row_count=stats["row_count"],
            column_count=stats["column_count"],
            missing_count=stats["missing_count"],
            duplicate_count=stats["duplicate_count"],
            quality_score=quality_report["quality_score"],
            current_version=0,
        )
        created = self.repo.create(dataset, col_meta)

        final_dir = self.settings.resolve_path(self.settings.UPLOAD_DIR) / str(user_id) / str(created.id)
        final_dir.mkdir(parents=True, exist_ok=True)
        final_path = final_dir / save_name
        save_path.rename(final_path)
        created.file_path = str(final_path)
        self.repo.update(created)
        shutil.rmtree(upload_root, ignore_errors=True)

        self.log_service.log_action(
            user_id,
            "upload",
            "dataset",
            created.id,
            f"上传数据集「{created.dataset_name}」{created.row_count} 行",
        )

        return self._to_summary(created)

    def list_datasets(self, user_id: int) -> list[dict]:
        return [self._to_summary(ds) for ds in self.repo.list_by_user(user_id)]

    def get_detail(self, dataset_id: int, user_id: int) -> dict:
        ds = self._get_owned(dataset_id, user_id)
        cols = self.repo.get_columns(dataset_id)
        data = self._to_summary(ds)
        data["processed_path"] = ds.processed_path
        data["columns"] = [ColumnInfo.model_validate(c).model_dump() for c in cols]
        return data

    def get_columns(self, dataset_id: int, user_id: int, source: str = "auto") -> list[dict]:
        ds = self._get_owned(dataset_id, user_id)
        if source == "auto":
            source = "processed" if ds.current_version > 0 and ds.processed_path else "original"
        if source == "processed" and not ds.processed_path:
            source = "original"
        df = load_dataframe(ds, source)
        db_cols = self.repo.get_columns(dataset_id)
        id_map = {c.column_name: c.id for c in db_cols}
        col_meta = attach_outlier_stats(df, infer_column_types(df))
        return [
            ColumnInfo.model_validate({**col, "id": id_map.get(col["column_name"], 0)}).model_dump()
            for col in col_meta
        ]

    def preview(
        self,
        dataset_id: int,
        user_id: int,
        page: int = 1,
        page_size: int | None = None,
        source: str = "original",
    ) -> dict:
        ds = self._get_owned(dataset_id, user_id)
        if source == "processed" and not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据，请先执行清洗或使用原始数据")
        page_size = page_size or self.settings.PREVIEW_PAGE_SIZE
        page = max(1, page)
        df = load_dataframe(ds, source)
        total_rows = len(df)
        total_pages = max(1, (total_rows + page_size - 1) // page_size)
        start = (page - 1) * page_size
        end = start + page_size
        slice_df = df.iloc[start:end].copy()
        rows = dataframe_to_records(slice_df)
        return PreviewResponse(
            columns=[str(c) for c in df.columns],
            rows=rows,
            page=page,
            page_size=page_size,
            total_rows=total_rows,
            total_pages=total_pages,
            source=source,
        ).model_dump()

    def delete(self, dataset_id: int, user_id: int) -> None:
        ds = self._get_owned(dataset_id, user_id)
        name = ds.dataset_name
        self.log_service.log_action(user_id, "delete", "dataset", dataset_id, f"删除数据集「{name}」")
        self.repo.delete(ds)

    def get_dataset_for_processing(self, dataset_id: int, user_id: int) -> Dataset:
        return self._get_owned(dataset_id, user_id)
