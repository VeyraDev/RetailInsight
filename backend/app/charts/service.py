import json

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.charts.generator import generate_chart_data
from app.charts.repository import ChartRepository
from app.charts.schemas import ChartGenerateRequest, ChartSaveRequest
from app.charts.templates import get_template, list_templates
from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository


class ChartService:
    def __init__(self, db: Session):
        self.db = db
        self.dataset_repo = DatasetRepository(db)
        self.chart_repo = ChartRepository(db)

    def list_templates(self) -> list[dict]:
        return list_templates()

    def _load_df(self, dataset_id: int, user_id: int, source: str) -> pd.DataFrame:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        if source == "processed" and not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据，请先清洗或选择原始数据")
        return load_dataframe(ds, source)

    def _body_to_config(self, body: ChartGenerateRequest) -> dict:
        if body.template_id:
            tpl = get_template(body.template_id)
            if tpl is None:
                raise HTTPException(status_code=400, detail=f"模板不存在: {body.template_id}")
            config = tpl.copy()
            config["source"] = body.source
            if body.chart_type:
                config["chart_type"] = body.chart_type
            if body.x_column or body.group_column:
                config["x_column"] = body.x_column or body.group_column
            if body.y_column or body.value_column:
                config["y_column"] = body.y_column or body.value_column
            if body.agg:
                config["agg"] = body.agg
            if body.title:
                config["title"] = body.title
            return config

        x_col = body.x_column or body.group_column
        if not x_col:
            raise HTTPException(status_code=400, detail="请指定分组列或 x_column")
        return {
            "chart_type": body.chart_type,
            "x_column": x_col,
            "y_column": body.y_column or body.value_column,
            "agg": body.agg,
            "time_grain": body.time_grain,
            "title": body.title,
            "source": body.source,
        }

    def generate(self, user_id: int, body: ChartGenerateRequest) -> dict:
        config = self._body_to_config(body)
        df = self._load_df(body.dataset_id, user_id, body.source)
        data = generate_chart_data(df, config)
        data["config"] = config
        if body.template_id:
            data["template_id"] = body.template_id
        return data

    def save(self, user_id: int, body: ChartSaveRequest) -> dict:
        ds = self.dataset_repo.get_by_id(body.dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        config = body.config.copy()
        if body.chart_data:
            config["last_result"] = body.chart_data
        chart = self.chart_repo.create(
            user_id=user_id,
            dataset_id=body.dataset_id,
            chart_name=body.chart_name,
            chart_type=body.chart_type,
            config=config,
        )
        self.db.commit()
        return {
            "id": chart.id,
            "chart_name": chart.chart_name,
            "chart_type": chart.chart_type,
            "dataset_id": chart.dataset_id,
            "created_at": chart.created_at.isoformat() if chart.created_at else "",
        }

    def list_charts(self, user_id: int, dataset_id: int | None = None) -> list[dict]:
        rows = self.chart_repo.list_charts(user_id, dataset_id)
        return [
            {
                "id": c.id,
                "dataset_id": c.dataset_id,
                "chart_name": c.chart_name,
                "chart_type": c.chart_type,
                "created_at": c.created_at.isoformat() if c.created_at else "",
            }
            for c in rows
        ]

    def get_chart(self, user_id: int, chart_id: int) -> dict:
        chart = self.chart_repo.get_by_id(chart_id, user_id)
        if chart is None:
            raise HTTPException(status_code=404, detail="图表不存在")
        config = json.loads(chart.config_json or "{}")
        result = {"id": chart.id, "chart_name": chart.chart_name, "chart_type": chart.chart_type,
                  "dataset_id": chart.dataset_id, "config": config,
                  "created_at": chart.created_at.isoformat() if chart.created_at else ""}
        if "last_result" in config:
            result["chart_data"] = config["last_result"]
        elif config.get("source") or config.get("x_column"):
            df = self._load_df(chart.dataset_id, user_id, config.get("source", "processed"))
            result["chart_data"] = generate_chart_data(df, config)
        return result

    def delete_chart(self, user_id: int, chart_id: int) -> None:
        chart = self.chart_repo.get_by_id(chart_id, user_id)
        if chart is None:
            raise HTTPException(status_code=404, detail="图表不存在")
        self.chart_repo.delete(chart)
        self.db.commit()
