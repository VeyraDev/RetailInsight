import numpy as np
import pandas as pd
from fastapi import HTTPException

AGG_LABELS = {
    "sum": "求和",
    "mean": "均值",
    "count": "计数",
    "max": "最大值",
    "min": "最小值",
}


def generate_chart_data(df: pd.DataFrame, config: dict) -> dict:
    chart_type = config.get("chart_type", "bar")
    if chart_type == "heatmap":
        return _heatmap(df, config)
    if chart_type == "scatter":
        return _scatter(df, config)
    if chart_type == "box":
        return _boxplot(df, config)
    if chart_type == "pie":
        return _pie(df, config)
    if chart_type == "histogram":
        return _histogram(df, config)
    if chart_type == "line" and config.get("time_grain"):
        return _time_line(df, config)
    return _grouped_bar_line(df, config)


def _resolve_columns(df: pd.DataFrame, x_col: str, y_col: str | None, agg: str) -> tuple[str, str | None]:
    if x_col not in df.columns:
        raise HTTPException(status_code=400, detail=f"列不存在: {x_col}")
    if agg != "count" and y_col:
        if y_col not in df.columns:
            raise HTTPException(status_code=400, detail=f"列不存在: {y_col}")
        if not pd.api.types.is_numeric_dtype(df[y_col]):
            raise HTTPException(status_code=400, detail=f"列 {y_col} 不是数值型")
    return x_col, y_col


def _aggregate(df: pd.DataFrame, group_col: str, value_col: str | None, agg: str) -> pd.DataFrame:
    if agg == "count":
        result = df.groupby(group_col, dropna=False).size().reset_index(name="value")
        result.columns = ["category", "value"]
        return result
    assert value_col
    grouped = df.groupby(group_col, dropna=False)[value_col]
    if agg == "sum":
        s = grouped.sum()
    elif agg == "mean":
        s = grouped.mean()
    elif agg == "max":
        s = grouped.max()
    elif agg == "min":
        s = grouped.min()
    else:
        raise HTTPException(status_code=400, detail=f"不支持的聚合: {agg}")
    result = s.reset_index()
    result.columns = ["category", "value"]
    return result


def _grouped_bar_line(df: pd.DataFrame, config: dict) -> dict:
    x_col = config["x_column"]
    y_col = config.get("y_column")
    agg = config.get("agg", "sum")
    chart_type = config.get("chart_type", "bar")
    _resolve_columns(df, x_col, y_col, agg)
    grouped = _aggregate(df, x_col, y_col, agg).sort_values("value", ascending=False)
    series_name = _series_name(y_col, agg)
    return {
        "chart_type": chart_type,
        "title": config.get("title") or f"{x_col} - {series_name}",
        "categories": grouped["category"].astype(str).tolist(),
        "series": [{"name": series_name, "data": grouped["value"].round(2).tolist()}],
        "x_axis_name": x_col,
        "y_axis_name": series_name,
    }


def _time_line(df: pd.DataFrame, config: dict) -> dict:
    x_col = config["x_column"]
    y_col = config.get("y_column", "Sales")
    if x_col not in df.columns:
        raise HTTPException(status_code=400, detail=f"日期列不存在: {x_col}")
    work = df.copy()
    work["_dt"] = pd.to_datetime(work[x_col], errors="coerce")
    work = work.dropna(subset=["_dt"])
    if work.empty:
        raise HTTPException(status_code=400, detail="无法解析日期列")
    grain = config.get("time_grain", "month")
    if grain == "month":
        work["_period"] = work["_dt"].dt.to_period("M").astype(str)
    else:
        work["_period"] = work["_dt"].dt.date.astype(str)
    grouped = work.groupby("_period")[y_col].sum().reset_index()
    grouped.columns = ["category", "value"]
    grouped = grouped.sort_values("category")
    return {
        "chart_type": "line",
        "title": config.get("title") or f"销售趋势（{y_col}）",
        "categories": grouped["category"].tolist(),
        "series": [{"name": f"{y_col}（求和）", "data": grouped["value"].round(2).tolist()}],
        "x_axis_name": "时间",
        "y_axis_name": y_col,
        "time_grain": grain,
    }


def _pie(df: pd.DataFrame, config: dict) -> dict:
    data = _grouped_bar_line(df, {**config, "chart_type": "pie"})
    data["chart_type"] = "pie"
    return data


def _scatter(df: pd.DataFrame, config: dict) -> dict:
    x_col = config["x_column"]
    y_col = config["y_column"]
    _resolve_columns(df, x_col, y_col, "sum")
    sample = df[[x_col, y_col]].dropna().head(500)
    points = [[round(float(r[x_col]), 2), round(float(r[y_col]), 2)] for _, r in sample.iterrows()]
    return {
        "chart_type": "scatter",
        "title": config.get("title") or f"{x_col} × {y_col}",
        "categories": [],
        "series": [{"name": f"{x_col}-{y_col}", "data": points}],
        "x_axis_name": x_col,
        "y_axis_name": y_col,
    }


def _boxplot(df: pd.DataFrame, config: dict) -> dict:
    x_col = config["x_column"]
    y_col = config["y_column"]
    _resolve_columns(df, x_col, y_col, "sum")
    categories = df[x_col].dropna().astype(str).unique().tolist()[:20]
    series = []
    for cat in categories:
        vals = df.loc[df[x_col].astype(str) == cat, y_col].dropna().tolist()
        if vals:
            series.append({"name": str(cat), "data": [round(float(v), 2) for v in vals[:200]]})
    return {
        "chart_type": "box",
        "title": config.get("title") or f"{y_col} 按 {x_col} 分布",
        "categories": [s["name"] for s in series],
        "series": series,
        "x_axis_name": x_col,
        "y_axis_name": y_col,
    }


def _heatmap(df: pd.DataFrame, config: dict) -> dict:
    numeric = df.select_dtypes(include=[np.number])
    if numeric.shape[1] < 2:
        raise HTTPException(status_code=400, detail="数值列不足，无法生成热力图")
    cols = list(numeric.columns[:15])
    corr = numeric[cols].corr().round(4)
    return {
        "chart_type": "heatmap",
        "title": config.get("title") or "指标相关性",
        "categories": cols,
        "series": [],
        "x_axis_name": "",
        "y_axis_name": "",
        "matrix": corr.values.tolist(),
        "labels": cols,
    }


def _histogram(df: pd.DataFrame, config: dict) -> dict:
    y_col = config.get("y_column") or config.get("x_column")
    if not y_col or y_col not in df.columns:
        raise HTTPException(status_code=400, detail="请指定数值列")
    values = pd.to_numeric(df[y_col], errors="coerce").dropna()
    if values.empty:
        raise HTTPException(status_code=400, detail=f"列 {y_col} 无有效数值")
    counts, edges = np.histogram(values, bins=min(20, max(5, int(len(values) ** 0.5))))
    categories = [f"{edges[i]:.2g}–{edges[i + 1]:.2g}" for i in range(len(counts))]
    return {
        "chart_type": "histogram",
        "title": config.get("title") or f"{y_col} 分布",
        "categories": categories,
        "series": [{"name": "频数", "data": [int(c) for c in counts]}],
        "x_axis_name": y_col,
        "y_axis_name": "频数",
    }


def _series_name(value_col: str | None, agg: str) -> str:
    agg_label = AGG_LABELS.get(agg, agg)
    if agg == "count":
        return "记录数"
    return f"{value_col}（{agg_label}）"
