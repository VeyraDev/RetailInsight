import pandas as pd

from app.quality.detectors import (
    detect_outliers_iqr,
    detect_outliers_isolation_forest,
    detect_outliers_zscore,
)

METHOD_LABELS = {
    "mean": "均值",
    "median": "中位数",
    "mode": "众数",
    "iqr": "IQR",
    "zscore": "Z-Score",
    "isolation_forest": "Isolation Forest",
}


def operation_to_label(op: dict) -> str:
    op_type = op.get("type", "")
    column = op.get("column", "")
    method = op.get("method", "")
    if op_type == "drop_duplicates":
        return "删除完全相同的重复行（保留一条）"
    if op_type == "drop_na_rows":
        return f"删除列「{column}」为空值的整行"
    if op_type == "fill_na":
        method_label = METHOD_LABELS.get(method, method)
        return f"将列「{column}」的空值填充为{method_label}"
    if op_type == "drop_outliers":
        method_label = METHOD_LABELS.get(method, method)
        return f"删除列「{column}」的{method_label}异常值所在行"
    if op_type == "cap_outliers":
        method_label = METHOD_LABELS.get(method, method)
        return f"将列「{column}」的{method_label}异常值截断到边界"
    return str(op_type)


def _outlier_mask(series: pd.Series, method: str) -> pd.Series:
    if method == "zscore":
        return detect_outliers_zscore(series)
    if method == "isolation_forest":
        return detect_outliers_isolation_forest(series)
    return detect_outliers_iqr(series)


def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates()


def drop_na_rows(df: pd.DataFrame, column: str | None = None) -> pd.DataFrame:
    if column:
        return df.dropna(subset=[column])
    return df.dropna()


def fill_na(df: pd.DataFrame, column: str, method: str) -> pd.DataFrame:
    out = df.copy()
    if column not in out.columns:
        raise ValueError(f"列不存在: {column}")
    series = out[column]
    if method == "mean":
        if not pd.api.types.is_numeric_dtype(series):
            raise ValueError(f"列 {column} 不是数值型，无法使用均值填充")
        out[column] = series.fillna(series.mean())
    elif method == "median":
        if not pd.api.types.is_numeric_dtype(series):
            raise ValueError(f"列 {column} 不是数值型，无法使用中位数填充")
        out[column] = series.fillna(series.median())
    elif method == "mode":
        mode_val = series.mode()
        fill = mode_val.iloc[0] if len(mode_val) else ""
        out[column] = series.fillna(fill)
    else:
        raise ValueError(f"不支持的填充方式: {method}")
    return out


def drop_outliers(df: pd.DataFrame, column: str, method: str = "iqr") -> pd.DataFrame:
    if column not in df.columns:
        raise ValueError(f"列不存在: {column}")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(f"列 {column} 不是数值型")
    mask = _outlier_mask(df[column], method)
    return df.loc[~mask].copy()


def cap_outliers(df: pd.DataFrame, column: str, method: str = "iqr") -> pd.DataFrame:
    out = df.copy()
    if column not in out.columns:
        raise ValueError(f"列不存在: {column}")
    series = pd.to_numeric(out[column], errors="coerce")
    if method == "zscore":
        mean = series.mean()
        std = series.std()
        if std and std > 0:
            lower = mean - 3 * std
            upper = mean + 3 * std
        else:
            return out
    elif method == "isolation_forest":
        mask = detect_outliers_isolation_forest(series)
        valid = series.dropna()
        if mask.any():
            lower = valid.min()
            upper = valid.max()
            clipped = series.copy()
            clipped.loc[mask] = series.median()
            out[column] = clipped
            return out
        return out
    else:
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
    out[column] = series.clip(lower=lower, upper=upper)
    return out


def apply_operations(df: pd.DataFrame, operations: list[dict]) -> pd.DataFrame:
    out = df.copy()
    for op in operations:
        op_type = op.get("type")
        if op_type == "drop_duplicates":
            out = drop_duplicates(out)
        elif op_type == "drop_na_rows":
            out = drop_na_rows(out, op.get("column"))
        elif op_type == "fill_na":
            out = fill_na(out, op["column"], op["method"])
        elif op_type == "drop_outliers":
            out = drop_outliers(out, op["column"], op.get("method") or "iqr")
        elif op_type == "cap_outliers":
            out = cap_outliers(out, op["column"], op.get("method") or "iqr")
        else:
            raise ValueError(f"不支持的操作: {op_type}")
    return out
