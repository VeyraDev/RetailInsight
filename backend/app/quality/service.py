from fastapi import HTTPException, Query
from sqlalchemy.orm import Session

from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository
from app.quality.scorer import compute_quality_report


class QualityService:
    def __init__(self, db: Session):
        self.db = db
        self.dataset_repo = DatasetRepository(db)

    def _get_dataset(self, dataset_id: int, user_id: int):
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        return ds

    def get_report(self, dataset_id: int, user_id: int, source: str = "original", persist: bool = False) -> dict:
        ds = self._get_dataset(dataset_id, user_id)
        if source == "processed" and not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据")
        df = load_dataframe(ds, source)
        report = compute_quality_report(df)
        report["dataset_id"] = dataset_id
        report["source"] = source
        if persist or source == "processed":
            ds.quality_score = report["quality_score"]
            self.dataset_repo.update(ds)
        return report

    def check_and_save(self, dataset_id: int, user_id: int, source: str = "original") -> dict:
        return self.get_report(dataset_id, user_id, source, persist=True)
