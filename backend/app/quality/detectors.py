import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_outliers_iqr(series: pd.Series) -> pd.Series:
    """返回布尔 mask，True 表示异常值。"""
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    if len(valid) < 4:
        return pd.Series(False, index=series.index)
    q1 = valid.quantile(0.25)
    q3 = valid.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return (s < lower) | (s > upper)


def detect_outliers_zscore(series: pd.Series, threshold: float = 3.0) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    if len(valid) < 2:
        return pd.Series(False, index=series.index)
    mean = valid.mean()
    std = valid.std()
    if std == 0 or np.isnan(std):
        return pd.Series(False, index=series.index)
    z = (s - mean) / std
    return z.abs() > threshold


def detect_outliers_isolation_forest(
    series: pd.Series,
    contamination: float = 0.05,
) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    if len(valid) < 10:
        return detect_outliers_iqr(s)
    clf = IsolationForest(
        contamination=min(0.5, max(0.01, contamination)),
        random_state=42,
        n_estimators=30,
        max_samples=min(256, len(valid)),
    )
    all_values = valid.values.reshape(-1, 1)
    clf.fit(all_values)
    preds = clf.predict(all_values)
    mask_valid = preds == -1
    result = pd.Series(False, index=series.index)
    result.loc[valid.index] = mask_valid
    return result


def combine_outlier_masks(*masks: pd.Series) -> pd.Series:
    if not masks:
        return pd.Series(dtype=bool)
    combined = masks[0].copy()
    for m in masks[1:]:
        combined = combined | m
    return combined


def outlier_mask_union(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    return combine_outlier_masks(
        detect_outliers_iqr(s),
        detect_outliers_zscore(s),
    )
