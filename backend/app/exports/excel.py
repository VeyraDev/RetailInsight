import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from app.models.analysis_task import AnalysisTask


def write_analysis_excel(task: AnalysisTask, out_path: Path) -> None:
    metrics = json.loads(task.metrics_json or "{}")
    params = json.loads(task.params_json or "{}")
    features = json.loads(task.feature_columns or "[]")

    wb = Workbook()
    ws = wb.active
    ws.title = "分析结果"

    bold = Font(bold=True)
    rows = [
        ("任务名称", task.task_name),
        ("分析类型", task.analysis_type),
        ("算法", task.algorithm),
        ("目标列", task.target_column or "—"),
        ("特征列", ", ".join(features) if features else "—"),
    ]
    for i, (k, v) in enumerate(rows, start=1):
        ws.cell(row=i, column=1, value=k).font = bold
        ws.cell(row=i, column=2, value=str(v))

    start = len(rows) + 2
    ws.cell(row=start, column=1, value="评估指标").font = bold
    row_idx = start + 1
    for name, val in metrics.items():
        if isinstance(val, (dict, list)):
            val = json.dumps(val, ensure_ascii=False)
        ws.cell(row=row_idx, column=1, value=name)
        ws.cell(row=row_idx, column=2, value=val)
        row_idx += 1

    if params:
        row_idx += 1
        ws.cell(row=row_idx, column=1, value="参数").font = bold
        for name, val in params.items():
            row_idx += 1
            if isinstance(val, (dict, list)):
                val = json.dumps(val, ensure_ascii=False)
            ws.cell(row=row_idx, column=1, value=name)
            ws.cell(row=row_idx, column=2, value=str(val))

    wb.save(out_path)


def dataframe_to_excel(df, out_path: Path) -> None:
    df.to_excel(out_path, index=False, engine="openpyxl")
