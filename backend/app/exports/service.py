import json
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.charts.generator import generate_chart_data
from app.charts.repository import ChartRepository
from app.core.config import get_settings
from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository
from app.exports.chart_image import save_chart_png
from app.exports.excel import dataframe_to_excel, write_analysis_excel
from app.exports.report import ReportBuilder
from app.exports.repository import ExportRecordRepository
from app.logs.service import LogService
from app.ml.repository import AnalysisTaskRepository


class ExportService:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.dataset_repo = DatasetRepository(db)
        self.export_repo = ExportRecordRepository(db)
        self.ml_repo = AnalysisTaskRepository(db)
        self.chart_repo = ChartRepository(db)
        self.log_service = LogService(db)

    def get_original_path(self, dataset_id: int, user_id: int) -> tuple[Path, str]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        path = Path(ds.file_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="原始文件不存在")
        return path, ds.file_name

    def get_cleaned_path(self, dataset_id: int, user_id: int) -> tuple[Path, str]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        if not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据，请先执行清洗")
        path = Path(ds.processed_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="清洗后文件不存在")
        filename = f"{ds.dataset_name}_cleaned.csv"
        return path, filename

    def export_cleaned_xlsx(self, dataset_id: int, user_id: int) -> tuple[Path, str]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        if not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据")
        df = load_dataframe(ds, "processed")
        out_dir = self.settings.resolve_path(self.settings.EXPORTS_DIR) / str(user_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{ds.dataset_name}_cleaned_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        out_path = out_dir / filename
        dataframe_to_excel(df, out_path)
        self._record_export(user_id, "cleaned_xlsx", str(out_path), dataset_id)
        return out_path, filename

    def generate_html_report(self, dataset_id: int, user_id: int) -> tuple[Path, str]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        html = self._render_report_html(dataset_id, user_id)
        report_dir = self.settings.resolve_path(self.settings.REPORTS_DIR) / str(user_id)
        report_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{ds.dataset_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        out_path = report_dir / filename
        out_path.write_text(html, encoding="utf-8")
        self._record_export(user_id, "html_report", str(out_path), dataset_id)
        return out_path, filename

    def generate_pdf_report(self, dataset_id: int, user_id: int) -> tuple[Path, str]:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        html_content = self._render_report_html(dataset_id, user_id)
        out_dir = self.settings.resolve_path(self.settings.EXPORTS_DIR) / str(user_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{ds.dataset_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        out_path = out_dir / filename
        self._html_to_pdf(html_content, out_path)
        self._record_export(user_id, "pdf_report", str(out_path), dataset_id)
        return out_path, filename

    def _render_report_html(self, dataset_id: int, user_id: int) -> str:
        return ReportBuilder(self.db).render_html(dataset_id, user_id)

    def export_analysis_excel(self, task_id: int, user_id: int) -> tuple[Path, str]:
        task = self.ml_repo.get_by_id(task_id, user_id)
        if task is None:
            raise HTTPException(status_code=404, detail="分析任务不存在")
        out_dir = self.settings.resolve_path(self.settings.EXPORTS_DIR) / str(user_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        filename = f"analysis_{task_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        out_path = out_dir / filename
        write_analysis_excel(task, out_path)
        self._record_export(user_id, "analysis_excel", str(out_path), task.dataset_id)
        return out_path, filename

    def export_chart_png(self, chart_id: int, user_id: int) -> tuple[Path, str]:
        chart = self.chart_repo.get_by_id(chart_id, user_id)
        if chart is None:
            raise HTTPException(status_code=404, detail="图表不存在")
        ds = self.dataset_repo.get_by_id(chart.dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        config = json.loads(chart.config_json or "{}")
        source = config.get("source", "processed" if ds.processed_path else "original")
        df = load_dataframe(ds, source)
        chart_data = config.get("last_result")
        if not chart_data:
            chart_data = generate_chart_data(df, config)
        out_dir = self.settings.resolve_path(self.settings.EXPORTS_DIR) / str(user_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        filename = f"chart_{chart_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        out_path = out_dir / filename
        save_chart_png(chart_data, out_path)
        self._record_export(user_id, "chart_png", str(out_path), chart.dataset_id)
        return out_path, filename

    def list_records(self, user_id: int, dataset_id: int | None = None) -> list[dict]:
        records = self.export_repo.list_records(user_id, dataset_id)
        return [
            {
                "id": r.id,
                "export_type": r.export_type,
                "target_id": r.target_id,
                "file_path": r.file_path,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in records
        ]

    def _record_export(
        self,
        user_id: int,
        export_type: str,
        file_path: str,
        target_id: int | None,
    ) -> None:
        self.export_repo.create(user_id, export_type, file_path, target_id)
        self.db.commit()

    def _html_to_pdf(self, html_content: str, out_path: Path) -> None:
        pdf_html = self._sanitize_html_for_pdf(html_content)
        try:
            from weasyprint import HTML

            HTML(string=pdf_html).write_pdf(str(out_path))
            return
        except Exception:
            pass
        try:
            from xhtml2pdf import pisa

            with open(out_path, "wb") as f:
                status = pisa.CreatePDF(pdf_html, dest=f, encoding="utf-8")
            if status.err:
                raise RuntimeError("xhtml2pdf 渲染失败")
            return
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"PDF 生成失败，请安装 WeasyPrint 或 xhtml2pdf：{exc}",
            ) from exc

    @staticmethod
    def _sanitize_html_for_pdf(html_content: str) -> str:
        """xhtml2pdf 不支持 CSS var()，替换为字面量。"""
        import re

        replacements = {
            r"var\(--green\)": "#2d5a3d",
            r"var\(--muted\)": "#6b6b6b",
            r"var\(--border\)": "#e8e8e8",
        }
        out = html_content
        for pattern, value in replacements.items():
            out = re.sub(pattern, value, out)
        return out
