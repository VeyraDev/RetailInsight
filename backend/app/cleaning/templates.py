import json

from sqlalchemy.orm import Session

from app.models.cleaning_template import CleaningTemplate


class TemplateRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_by_user(self, user_id: int) -> list[CleaningTemplate]:
        return (
            self.db.query(CleaningTemplate)
            .filter(CleaningTemplate.user_id == user_id)
            .order_by(CleaningTemplate.created_at.desc())
            .all()
        )

    def get_by_id(self, template_id: int, user_id: int) -> CleaningTemplate | None:
        return (
            self.db.query(CleaningTemplate)
            .filter(CleaningTemplate.id == template_id, CleaningTemplate.user_id == user_id)
            .first()
        )

    def create(self, user_id: int, name: str, operations: list[dict]) -> CleaningTemplate:
        tpl = CleaningTemplate(
            user_id=user_id,
            name=name,
            operations_json=json.dumps(operations, ensure_ascii=False),
        )
        self.db.add(tpl)
        self.db.commit()
        self.db.refresh(tpl)
        return tpl

    def delete(self, tpl: CleaningTemplate) -> None:
        self.db.delete(tpl)
        self.db.commit()
