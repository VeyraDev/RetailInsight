import pandas as pd

from app.quality.detectors import (
    detect_outliers_iqr,
    detect_outliers_isolation_forest,
    detect_outliers_zscore,
    outlier_mask_union,
)


def infer_column_types(df: pd.DataFrame) -> list[dict]:
    """推断列类型并返回字段元信息列表。"""
    rows = len(df)
    result: list[dict] = []
    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum())
        missing_rate = float(missing_count / rows) if rows else 0.0
        unique_count = int(series.nunique(dropna=True))
        data_type, is_numeric = _detect_type(series)
        result.append(
            {
                "column_name": str(col),
                "data_type": data_type,
                "missing_count": missing_count,
                "missing_rate": round(missing_rate, 4),
                "unique_count": unique_count,
                "is_numeric": is_numeric,
            }
        )
    return result


def _detect_type(series: pd.Series) -> tuple[str, bool]:
    if pd.api.types.is_numeric_dtype(series):
        return "numeric", True
    coerced = pd.to_numeric(series, errors="coerce")
    if coerced.notna().sum() >= max(3, int(len(series) * 0.5)):
        return "numeric", True
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime", False
    parsed = pd.to_datetime(series, errors="coerce")
    if parsed.notna().sum() >= max(1, int(len(series) * 0.8)):
        return "datetime", False
    if pd.api.types.is_bool_dtype(series):
        return "boolean", False
    return "text", False


def dataset_stats(df: pd.DataFrame) -> dict:
    row_count = len(df)
    missing_count = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    return {
        "row_count": row_count,
        "column_count": len(df.columns),
        "missing_count": missing_count,
        "duplicate_count": duplicate_count,
    }


def attach_outlier_stats(df: pd.DataFrame, columns: list[dict]) -> list[dict]:
    """为列元信息补充异常值统计（与质量检测一致）。"""
    out: list[dict] = []
    for col in columns:
        item = dict(col)
        name = item["column_name"]
        if name not in df.columns or not item.get("is_numeric"):
            item.setdefault("outlier_iqr", 0)
            item.setdefault("outlier_zscore", 0)
            item.setdefault("outlier_iforest", 0)
            item.setdefault("outlier_union", 0)
            out.append(item)
            continue
        series = df[name]
        if not pd.api.types.is_numeric_dtype(series):
            series = pd.to_numeric(series, errors="coerce")
        iqr_count = int(detect_outliers_iqr(series).sum())
        zscore_count = int(detect_outliers_zscore(series).sum())
        iforest_count = int(detect_outliers_isolation_forest(series).sum())
        union_count = int(outlier_mask_union(series).sum())
        item["outlier_iqr"] = iqr_count
        item["outlier_zscore"] = zscore_count
        item["outlier_iforest"] = iforest_count
        item["outlier_union"] = union_count
        out.append(item)
    return out
