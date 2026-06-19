CHART_TEMPLATES = [
    {
        "id": "trend",
        "name": "销售趋势分析",
        "description": "按时间聚合销售额",
        "chart_type": "line",
        "x_column": "Order Date",
        "y_column": "Sales",
        "agg": "sum",
        "time_grain": "month",
    },
    {
        "id": "region_bar",
        "name": "地区销售对比",
        "description": "各地区销售额汇总",
        "chart_type": "bar",
        "x_column": "Region",
        "y_column": "Sales",
        "agg": "sum",
    },
    {
        "id": "category_pie",
        "name": "品类贡献",
        "description": "各品类销售额占比",
        "chart_type": "pie",
        "x_column": "Category",
        "y_column": "Sales",
        "agg": "sum",
    },
    {
        "id": "profit_box",
        "name": "利润分布",
        "description": "各品类利润箱线图",
        "chart_type": "box",
        "x_column": "Category",
        "y_column": "Profit",
        "agg": "none",
    },
    {
        "id": "sales_profit_scatter",
        "name": "销售-利润关系",
        "description": "销售额与利润散点",
        "chart_type": "scatter",
        "x_column": "Sales",
        "y_column": "Profit",
        "agg": "none",
    },
    {
        "id": "sales_histogram",
        "name": "销售额分布",
        "description": "Sales 字段直方图",
        "chart_type": "histogram",
        "x_column": "Sales",
        "y_column": "Sales",
        "agg": "none",
    },
    {
        "id": "correlation_heatmap",
        "name": "指标相关性",
        "description": "数值列相关矩阵热力图",
        "chart_type": "heatmap",
        "x_column": "",
        "y_column": "",
        "agg": "none",
    },
]


def get_template(template_id: str) -> dict | None:
    for t in CHART_TEMPLATES:
        if t["id"] == template_id:
            return t.copy()
    return None


def list_templates() -> list[dict]:
    return [t.copy() for t in CHART_TEMPLATES]
