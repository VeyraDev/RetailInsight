from sqlalchemy.orm import Session

from app.models.export_record import ExportRecord


class ExportRecordRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        export_type: str,
        file_path: str,
        target_id: int | None = None,
    ) -> ExportRecord:
        record = ExportRecord(
            user_id=user_id,
            export_type=export_type,
            target_id=target_id,
            file_path=file_path,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def list_records(
        self,
        user_id: int,
        dataset_id: int | None = None,
        limit: int = 50,
    ) -> list[ExportRecord]:
        q = self.db.query(ExportRecord).filter(ExportRecord.user_id == user_id)
        if dataset_id is not None:
            q = q.filter(ExportRecord.target_id == dataset_id)
        return q.order_by(ExportRecord.created_at.desc()).limit(limit).all()
