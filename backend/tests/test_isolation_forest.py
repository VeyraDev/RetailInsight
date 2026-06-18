import pandas as pd

from app.quality.detectors import detect_outliers_isolation_forest


def test_isolation_forest_short_series():
    s = pd.Series([1, 2, 3])
    mask = detect_outliers_isolation_forest(s)
    assert mask.sum() == 0


def test_isolation_forest_finds_outlier():
    values = [10.0] * 50 + [1000.0]
    s = pd.Series(values)
    mask = detect_outliers_isolation_forest(s)
    assert mask.iloc[-1]
