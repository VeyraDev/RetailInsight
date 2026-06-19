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
    "constant": "指定值",
    "iqr": "IQR",
    "zscore": "Z-Score",
    "isolation_forest": "Isolation Forest",
    "numeric": "数值",
    "datetime": "日期",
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
        if method == "constant":
            return f"将列「{column}」的空值填充为指定值「{op.get('value', '')}」"
        return f"将列「{column}」的空值填充为{method_label}"
    if op_type == "drop_high_missing_cols":
        threshold = op.get("threshold", 0.5)
        return f"删除缺失率超过 {int(float(threshold) * 100)}% 的列"
    if op_type == "convert_type":
        target = METHOD_LABELS.get(op.get("target_type", ""), op.get("target_type", ""))
        return f"将列「{column}」转换为{target}类型"
    if op_type == "drop_outliers":
        method_label = METHOD_LABELS.get(method, method)
        return f"删除列「{column}」的{method_label}异常值所在行"
    if op_type == "cap_outliers":
        method_label = METHOD_LABELS.get(method, method)
        return f"将列「{column}」的{method_label}异常值截断到边界"
    return str(op_type)


def _numeric_series(df: pd.DataFrame, column: str) -> pd.Series:
    if column not in df.columns:
        raise ValueError(f"列不存在: {column}")
    series = pd.to_numeric(df[column], errors="coerce")
    if series.notna().sum() < 3:
        raise ValueError(f"列 {column} 有效数值不足，无法进行异常值处理")
    return series


def _outlier_mask(series: pd.Series, method: str) -> pd.Series:
    if method == "zscore":
        return detect_outliers_zscore(series)
    if method == "isolation_forest":
        return detect_outliers_isolation_forest(series)
    return detect_outliers_iqr(series)


def _cap_bounds(series: pd.Series, method: str) -> tuple[float, float]:
    if method == "zscore":
        mean = series.mean()
        std = series.std()
        if not std or std <= 0 or pd.isna(std):
            return float(series.min()), float(series.max())
        return float(mean - 3 * std), float(mean + 3 * std)
    if method == "isolation_forest":
        mask = detect_outliers_isolation_forest(series)
        inliers = series[~mask]
        if inliers.empty:
            return float(series.min()), float(series.max())
        return float(inliers.min()), float(inliers.max())
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)


def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates()


def drop_na_rows(df: pd.DataFrame, column: str | None = None) -> pd.DataFrame:
    if column:
        return df.dropna(subset=[column])
    return df.dropna()


def fill_na(df: pd.DataFrame, column: str, method: str, value=None) -> pd.DataFrame:
    out = df.copy()
    if column not in out.columns:
        raise ValueError(f"列不存在: {column}")
    series = out[column]
    if method == "mean":
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.notna().sum() < 1:
            raise ValueError(f"列 {column} 不是数值型，无法使用均值填充")
        out[column] = numeric.fillna(numeric.mean())
    elif method == "median":
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.notna().sum() < 1:
            raise ValueError(f"列 {column} 不是数值型，无法使用中位数填充")
        out[column] = numeric.fillna(numeric.median())
    elif method == "mode":
        mode_val = series.mode()
        fill = mode_val.iloc[0] if len(mode_val) else ""
        out[column] = series.fillna(fill)
    elif method == "constant":
        if value is None or value == "":
            raise ValueError("指定值填充需要提供 value 参数")
        numeric = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
        fill_value = numeric if pd.notna(numeric) else value
        out[column] = series.fillna(fill_value)
    else:
        raise ValueError(f"不支持的填充方式: {method}")
    return out


def drop_high_missing_cols(df: pd.DataFrame, threshold: float = 0.5) -> pd.DataFrame:
    if not 0 <= threshold <= 1:
        raise ValueError("threshold 必须在 0~1 之间")
    rows = max(1, len(df))
    drop_cols = [c for c in df.columns if df[c].isna().sum() / rows > threshold]
    if not drop_cols:
        return df.copy()
    return df.drop(columns=drop_cols)


def convert_type(df: pd.DataFrame, column: str, target_type: str) -> pd.DataFrame:
    out = df.copy()
    if column not in out.columns:
        raise ValueError(f"列不存在: {column}")
    series = out[column]
    if target_type == "numeric":
        converted = pd.to_numeric(series, errors="coerce")
        if converted.notna().sum() < max(1, int(len(series) * 0.1)):
            raise ValueError(f"列 {column} 无法转换为数值类型")
        out[column] = converted
    elif target_type == "datetime":
        converted = pd.to_datetime(series, errors="coerce")
        if converted.notna().sum() < max(1, int(len(series) * 0.1)):
            raise ValueError(f"列 {column} 无法转换为日期类型")
        out[column] = converted
    else:
        raise ValueError(f"不支持的目标类型: {target_type}")
    return out


def drop_outliers(df: pd.DataFrame, column: str, method: str = "iqr") -> pd.DataFrame:
    series = _numeric_series(df, column)
    mask = _outlier_mask(series, method)
    return df.loc[~mask.fillna(False)].copy()


def cap_outliers(df: pd.DataFrame, column: str, method: str = "iqr") -> pd.DataFrame:
    out = df.copy()
    series = _numeric_series(out, column)
    lower, upper = _cap_bounds(series, method)
    if lower > upper:
        lower, upper = upper, lower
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
            out = fill_na(out, op["column"], op["method"], op.get("value"))
        elif op_type == "drop_high_missing_cols":
            out = drop_high_missing_cols(out, float(op.get("threshold", 0.5)))
        elif op_type == "convert_type":
            out = convert_type(out, op["column"], op.get("target_type") or "numeric")
        elif op_type == "drop_outliers":
            out = drop_outliers(out, op["column"], op.get("method") or "iqr")
        elif op_type == "cap_outliers":
            out = cap_outliers(out, op["column"], op.get("method") or "iqr")
        else:
            raise ValueError(f"不支持的操作: {op_type}")
    return out
