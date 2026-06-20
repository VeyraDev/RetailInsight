import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.charts.generator import generate_chart_data
from app.charts.repository import ChartRepository
from app.cleaning.repository import CleaningRepository
from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository
from app.exports.chart_image import chart_data_to_base64
from app.ml.repository import AnalysisTaskRepository
from app.quality.scorer import compute_quality_report

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


class ReportBuilder:
    def __init__(self, db: Session):
        self.db = db
        self.dataset_repo = DatasetRepository(db)
        self.cleaning_repo = CleaningRepository(db)
        self.ml_repo = AnalysisTaskRepository(db)
        self.chart_repo = ChartRepository(db)

    def build_context(self, dataset_id: int, user_id: int) -> dict:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise ValueError("数据集不存在")

        source = "processed" if ds.processed_path else "original"
        df = load_dataframe(ds, source)
        quality = compute_quality_report(df)

        quality_original = None
        if ds.processed_path:
            try:
                df_orig = load_dataframe(ds, "original")
                quality_original = compute_quality_report(df_orig)
            except Exception:
                quality_original = None

        cleaning_tasks = self.cleaning_repo.list_by_user(user_id, dataset_id)
        latest_clean = cleaning_tasks[0] if cleaning_tasks else None
        cleaning_summary = None
        if latest_clean:
            ops = [
                {
                    "type": r.rule_type,
                    "column": r.target_column,
                    "method": r.method,
                }
                for r in sorted(latest_clean.rules, key=lambda x: x.order_index)
            ]
            from app.cleaning.operations import operation_to_label

            cleaning_summary = {
                "version": latest_clean.version,
                "before_rows": latest_clean.before_rows,
                "after_rows": latest_clean.after_rows,
                "before_missing": latest_clean.before_missing,
                "after_missing": latest_clean.after_missing,
                "before_quality": latest_clean.before_quality,
                "after_quality": latest_clean.after_quality,
                "operation_labels": [operation_to_label(op) for op in ops],
            }

        stats_summary = self._describe_numeric(df)
        ml_tasks = self.ml_repo.list_tasks(user_id, dataset_id)
        ml_rows = []
        for t in ml_tasks[:12]:
            raw_result = json.loads(t.metrics_json or "{}")
            metrics = raw_result.get("metrics", raw_result)
            ml_rows.append({
                "task_name": t.task_name,
                "analysis_type": t.analysis_type,
                "algorithm": t.algorithm,
                "metrics": metrics,
                "created_at": (
                    t.created_at.strftime("%Y-%m-%d %H:%M")
                    if t.created_at else ""
                ),
            })

        chart_images = []
        charts = self.chart_repo.list_charts(user_id, dataset_id)[:3]
        for ch in charts:
            config = json.loads(ch.config_json or "{}")
            chart_data = config.get("last_result")
            if not chart_data:
                try:
                    chart_data = generate_chart_data(df, config)
                except Exception:
                    continue
            try:
                b64 = chart_data_to_base64(chart_data)
                chart_images.append({
                    "name": ch.chart_name,
                    "chart_type": ch.chart_type,
                    "image_base64": b64,
                })
            except Exception:
                continue

        conclusions = self._build_conclusions(quality, cleaning_summary, ml_rows)

        return {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dataset": {
                "id": ds.id,
                "name": ds.dataset_name,
                "file_name": ds.file_name,
                "row_count": ds.row_count,
                "column_count": ds.column_count,
                "has_processed": bool(ds.processed_path),
                "source": source,
            },
            "quality": quality,
            "quality_original": quality_original,
            "cleaning": cleaning_summary,
            "stats": stats_summary,
            "ml_tasks": ml_rows,
            "chart_images": chart_images,
            "conclusions": conclusions,
        }

    def render_html(self, dataset_id: int, user_id: int) -> str:
        ctx = self.build_context(dataset_id, user_id)
        env = Environment(
            loader=FileSystemLoader(str(TEMPLATE_DIR)),
            autoescape=select_autoescape(["html", "xml"]),
        )
        template = env.get_template("report.html.j2")
        return template.render(**ctx)

    def _describe_numeric(self, df: pd.DataFrame) -> dict:
        numeric = df.select_dtypes(include=[np.number])
        if numeric.empty:
            return {"columns": [], "rows": []}
        desc = numeric.describe().round(2)
        rows = []
        for idx in desc.index:
            rows.append({
                "stat": str(idx),
                "values": {col: desc.loc[idx, col] for col in desc.columns},
            })
        return {"columns": list(desc.columns), "rows": rows}

    def _build_conclusions(
        self,
        quality: dict,
        cleaning: dict | None,
        ml_rows: list[dict],
    ) -> list[str]:
        tips: list[str] = []
        score = quality.get("quality_score", 0)
        if score >= 90:
            tips.append(f"数据质量评分 {score} 分，整体质量优秀，适合直接用于经营分析。")
        elif score >= 70:
            tips.append(f"数据质量评分 {score} 分，建议关注缺失与异常字段后再建模。")
        else:
            tips.append(f"数据质量评分 {score} 分偏低，建议优先完成清洗流水线。")

        if cleaning:
            tips.append(
                f"最近清洗版本 v{cleaning['version']}：行数 {cleaning['before_rows']}→{cleaning['after_rows']}，"
                f"缺失 {cleaning['before_missing']}→{cleaning['after_missing']}。"
            )

        for row in ml_rows:
            m = row.get("metrics", {})
            if row["analysis_type"] == "classification" and m.get("f1") is not None:
                tips.append(
                    f"亏损识别（{row['algorithm']}）F1={m.get('f1')}，可用于筛查低利润订单。"
                )
            elif row["analysis_type"] == "regression" and m.get("r2") is not None:
                tips.append(
                    f"销售额预测（{row['algorithm']}）R²={m.get('r2')}，MAE={m.get('mae')}。"
                )
            elif row["analysis_type"] == "clustering" and m.get("silhouette") is not None:
                tips.append(
                    f"订单分群（{row['algorithm']}）轮廓系数={m.get('silhouette')}，簇数={m.get('n_clusters', '—')}。"
                )

        if not ml_rows:
            tips.append("尚未运行机器学习分析，建议在「机器学习」页完成三类场景对比。")

        return tips[:8]
