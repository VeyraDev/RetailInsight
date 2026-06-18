import pandas as pd

from app.datasets.inference import _detect_type
from app.quality.detectors import (
    detect_outliers_iqr,
    detect_outliers_isolation_forest,
    detect_outliers_zscore,
    outlier_mask_union,
)


def compute_quality_score(
    missing_rate: float,
    duplicate_rate: float,
    outlier_rate: float,
) -> float:
    """各维度 rate 为 0~1，权重之和为 100。"""
    penalty = (
        min(1.0, missing_rate) * 40
        + min(1.0, duplicate_rate) * 30
        + min(1.0, outlier_rate) * 30
    )
    return round(max(0.0, 100.0 - penalty), 2)


def compute_quality_report(df: pd.DataFrame) -> dict:
    rows = len(df)
    cols = len(df.columns)
    total_cells = max(1, rows * cols)

    missing_count = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    missing_rate = missing_count / total_cells
    duplicate_rate = duplicate_count / max(1, rows)

    column_issues: list[dict] = []
    outlier_cells = 0
    numeric_cells = 0

    for col in df.columns:
        series = df[col]
        miss = int(series.isna().sum())
        miss_rate = float(miss / max(1, rows))
        _, is_numeric = _detect_type(series)
        iqr_count = 0
        zscore_count = 0
        iforest_count = 0
        union_count = 0

        if is_numeric:
            valid = series.dropna()
            numeric_cells += len(valid)
            iqr_mask = detect_outliers_iqr(series)
            z_mask = detect_outliers_zscore(series)
            if_mask = detect_outliers_isolation_forest(series)
            union_mask = outlier_mask_union(series)
            iqr_count = int(iqr_mask.sum())
            zscore_count = int(z_mask.sum())
            iforest_count = int(if_mask.sum())
            union_count = int(union_mask.sum())
            outlier_cells += union_count

        column_issues.append(
            {
                "column_name": str(col),
                "missing_count": miss,
                "missing_rate": round(miss_rate, 4),
                "is_numeric": is_numeric,
                "outlier_iqr": iqr_count,
                "outlier_zscore": zscore_count,
                "outlier_iforest": iforest_count,
                "outlier_union": union_count,
            }
        )

    outlier_rate = outlier_cells / max(1, numeric_cells)
    score = compute_quality_score(missing_rate, duplicate_rate, outlier_rate)

    column_issues.sort(key=lambda x: (x["missing_count"] + x["outlier_union"]), reverse=True)

    suggestions = _build_suggestions(column_issues, duplicate_count, score)

    return {
        "quality_score": score,
        "row_count": rows,
        "column_count": cols,
        "missing_count": missing_count,
        "duplicate_count": duplicate_count,
        "outlier_count": outlier_cells,
        "missing_rate": round(missing_rate, 4),
        "duplicate_rate": round(duplicate_rate, 4),
        "outlier_rate": round(outlier_rate, 4),
        "column_issues": column_issues,
        "suggestions": suggestions,
    }


def _build_suggestions(column_issues: list[dict], duplicate_count: int, score: float) -> list[str]:
    tips: list[str] = []
    if duplicate_count > 0:
        tips.append("存在重复行，建议先执行「去重」操作。")
    top_missing = [c for c in column_issues if c["missing_count"] > 0][:3]
    for c in top_missing:
        if c["is_numeric"]:
            tips.append(f"列「{c['column_name']}」有 {c['missing_count']} 个缺失值，可用中位数填充。")
        else:
            tips.append(f"列「{c['column_name']}」有 {c['missing_count']} 个缺失值，可用众数填充。")
    top_outlier = [c for c in column_issues if c["outlier_union"] > 0][:3]
    for c in top_outlier:
        tips.append(f"列「{c['column_name']}」检测到 {c['outlier_union']} 个异常值，可考虑截断或删行。")
    if score >= 90:
        tips.append("数据质量较好，可直接进行统计分析与可视化。")
    elif score < 70:
        tips.append("数据质量偏低，建议完成清洗后再建模分析。")
    return tips[:6]
