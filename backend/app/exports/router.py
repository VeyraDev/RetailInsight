from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.exports.service import ExportService
from app.logs.service import LogService
from app.models.user import User

router = APIRouter(prefix="/api/export", tags=["导出"])


@router.get("/dataset/{dataset_id}")
def export_original(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, filename = ExportService(db).get_original_path(dataset_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "dataset", dataset_id, f"导出原始文件 {filename}"
    )
    db.commit()
    return FileResponse(path, filename=filename, media_type="application/octet-stream")


@router.get("/cleaned/{dataset_id}")
def export_cleaned(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    path, filename = ExportService(db).get_cleaned_path(dataset_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "dataset", dataset_id, f"导出清洗后 CSV {filename}"
    )
    db.commit()
    return FileResponse(path, filename=filename, media_type="text/csv")


@router.get("/cleaned/{dataset_id}/xlsx")
def export_cleaned_xlsx(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = ExportService(db)
    path, filename = svc.export_cleaned_xlsx(dataset_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "dataset", dataset_id, f"导出清洗后 Excel {filename}"
    )
    db.commit()
    return FileResponse(
        path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/report/{dataset_id}")
def export_html_report(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = ExportService(db)
    path, filename = svc.generate_html_report(dataset_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "dataset", dataset_id, f"导出 HTML 报告 {filename}"
    )
    db.commit()
    return FileResponse(path, filename=filename, media_type="text/html; charset=utf-8")


@router.get("/report/{dataset_id}/pdf")
def export_pdf_report(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = ExportService(db)
    path, filename = svc.generate_pdf_report(dataset_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "dataset", dataset_id, f"导出 PDF 报告 {filename}"
    )
    db.commit()
    return FileResponse(path, filename=filename, media_type="application/pdf")


@router.get("/analysis/{task_id}")
def export_analysis(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = ExportService(db)
    path, filename = svc.export_analysis_excel(task_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "analysis_task", task_id, f"导出 ML 结果 Excel {filename}"
    )
    db.commit()
    return FileResponse(
        path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/chart/{chart_id}")
def export_chart(
    chart_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    svc = ExportService(db)
    path, filename = svc.export_chart_png(chart_id, current_user.id)
    LogService(db).log_action(
        current_user.id, "export", "chart", chart_id, f"导出图表 PNG {filename}"
    )
    db.commit()
    return FileResponse(path, filename=filename, media_type="image/png")


@router.get("/records")
def list_export_records(
    dataset_id: int | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = ExportService(db).list_records(current_user.id, dataset_id)
    return {"code": 0, "data": data, "msg": "ok"}
