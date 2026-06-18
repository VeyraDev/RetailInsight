import shutil
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.dataset import Dataset
from app.models.dataset_column import DatasetColumn


class DatasetRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_user(self, user_id: int) -> list[Dataset]:
        return (
            self.db.query(Dataset)
            .filter(Dataset.user_id == user_id)
            .order_by(Dataset.created_at.desc())
            .all()
        )

    def get_by_id(self, dataset_id: int, user_id: int) -> Dataset | None:
        return (
            self.db.query(Dataset)
            .filter(Dataset.id == dataset_id, Dataset.user_id == user_id)
            .first()
        )

    def create(self, dataset: Dataset, columns: list[dict]) -> Dataset:
        self.db.add(dataset)
        self.db.flush()
        for col in columns:
            self.db.add(DatasetColumn(dataset_id=dataset.id, **col))
        self.db.commit()
        self.db.refresh(dataset)
        return dataset

    def update(self, dataset: Dataset) -> Dataset:
        self.db.commit()
        self.db.refresh(dataset)
        return dataset

    def delete(self, dataset: Dataset) -> None:
        settings = get_settings()
        user_dir_upload = Path(dataset.file_path).parent
        user_dir_processed = settings.resolve_path(settings.PROCESSED_DIR) / str(dataset.user_id) / str(dataset.id)
        self.db.delete(dataset)
        self.db.commit()
        if user_dir_upload.exists():
            shutil.rmtree(user_dir_upload, ignore_errors=True)
        if user_dir_processed.exists():
            shutil.rmtree(user_dir_processed, ignore_errors=True)

    def get_columns(self, dataset_id: int) -> list[DatasetColumn]:
        return (
            self.db.query(DatasetColumn)
            .filter(DatasetColumn.dataset_id == dataset_id)
            .order_by(DatasetColumn.id)
            .all()
        )

    def refresh_columns(self, dataset_id: int, columns: list[dict]) -> None:
        self.db.query(DatasetColumn).filter(DatasetColumn.dataset_id == dataset_id).delete()
        for col in columns:
            self.db.add(DatasetColumn(dataset_id=dataset_id, **col))
        self.db.commit()
