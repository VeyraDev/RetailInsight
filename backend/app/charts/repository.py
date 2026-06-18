import json

from sqlalchemy.orm import Session

from app.models.chart import Chart


class ChartRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        dataset_id: int,
        chart_name: str,
        chart_type: str,
        config: dict,
    ) -> Chart:
        chart = Chart(
            user_id=user_id,
            dataset_id=dataset_id,
            chart_name=chart_name,
            chart_type=chart_type,
            config_json=json.dumps(config, ensure_ascii=False),
        )
        self.db.add(chart)
        self.db.flush()
        return chart

    def list_charts(self, user_id: int, dataset_id: int | None = None) -> list[Chart]:
        q = self.db.query(Chart).filter(Chart.user_id == user_id)
        if dataset_id is not None:
            q = q.filter(Chart.dataset_id == dataset_id)
        return q.order_by(Chart.created_at.desc()).all()

    def get_by_id(self, chart_id: int, user_id: int) -> Chart | None:
        return (
            self.db.query(Chart)
            .filter(Chart.id == chart_id, Chart.user_id == user_id)
            .first()
        )

    def delete(self, chart: Chart) -> None:
        self.db.delete(chart)
