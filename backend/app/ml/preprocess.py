import pandas as pd
from fastapi import HTTPException

DEFAULT_CLUSTER_FEATURES = ["Sales", "Profit", "Quantity", "Discount"]
DEFAULT_CATEGORICAL = ["Region", "Category", "Segment", "Ship Mode", "Sub-Category"]
MAX_FEATURES = 50
RANDOM_STATE = 42

# 标准列名 -> 常见别名（含中文表头）
COLUMN_ALIASES: dict[str, list[str]] = {
    "Sales": ["sales", "SALES", "销售额", "销售金额", "销量额", "营收", "收入"],
    "Profit": ["profit", "PROFIT", "利润", "盈利", "毛利", "净利润"],
    "Quantity": ["quantity", "QUANTITY", "数量", "销售数量", "销量", "售出数量"],
    "Discount": ["discount", "DISCOUNT", "折扣", "折扣率", "打折"],
    "Region": ["region", "REGION", "地区", "区域", "大区", "销售区域", "省份", "城市"],
    "Category": ["category", "CATEGORY", "品类", "类别", "产品类别", "商品类别"],
    "Segment": ["segment", "SEGMENT", "细分", "客户细分", "细分市场", "客户类型"],
    "Ship Mode": ["ship mode", "ship_mode", "运输方式", "配送方式", "物流方式"],
    "Sub-Category": ["sub-category", "sub_category", "subcategory", "子类别", "子品类"],
    "Order Date": ["order date", "order_date", "订单日期", "日期", "下单日期"],
    "Unit Price": ["unit price", "unit_price", "单价", "售价", "价格"],
    "Promotion": ["promotion", "PROMOTION", "促销", "是否促销", "活动"],
    "Customer Rating": ["customer rating", "customer_rating", "客户评分", "评分", "用户评价"],
}

SKIP_FEATURE_IDS = {
    "row id",
    "order id",
    "customer id",
    "product id",
    "postal code",
    "order date",
    "ship date",
    "日期",
    "订单日期",
}


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """统一列名：去 BOM/空格，并映射中英文别名到 Superstore 标准列名。"""
    work = df.copy()
    work.columns = [str(c).strip().lstrip("\ufeff") for c in work.columns]

    rename: dict[str, str] = {}
    existing = set(work.columns)
    lower_to_actual = {c.lower(): c for c in work.columns}

    for standard, aliases in COLUMN_ALIASES.items():
        if standard in existing:
            continue
        for alias in aliases:
            if alias in existing:
                rename[alias] = standard
                break
            actual = lower_to_actual.get(alias.lower())
            if actual:
                rename[actual] = standard
                break

    if rename:
        work = work.rename(columns=rename)
    return work


def _resolve_column_names(df: pd.DataFrame, names: list[str]) -> list[str]:
    resolved: list[str] = []
    lower_map = {c.lower(): c for c in df.columns}
    for name in names:
        if name in df.columns:
            resolved.append(name)
        elif name.lower() in lower_map:
            resolved.append(lower_map[name.lower()])
    return resolved


def _resolve_target_column(df: pd.DataFrame, target: str) -> str:
    if target in df.columns:
        return target
    lower_map = {c.lower(): c for c in df.columns}
    if target.lower() in lower_map:
        return lower_map[target.lower()]
    for alias in COLUMN_ALIASES.get(target, []):
        if alias in df.columns:
            return alias
        actual = lower_map.get(alias.lower())
        if actual:
            return actual
    return target


def _coerce_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    for col in work.columns:
        if pd.api.types.is_numeric_dtype(work[col]):
            continue
        coerced = pd.to_numeric(work[col], errors="coerce")
        if coerced.notna().sum() >= max(3, int(len(work) * 0.5)):
            work[col] = coerced
    return work


def _auto_numeric_features(df: pd.DataFrame, limit: int = 4) -> list[str]:
    cols: list[str] = []
    for col in df.columns:
        key = str(col).lower()
        if key in SKIP_FEATURE_IDS or col in SKIP_FEATURE_IDS:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            cols.append(col)
    return cols[:limit]


def _fill_missing(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_numeric_dtype(out[col]):
            out[col] = out[col].fillna(out[col].median())
        else:
            mode = out[col].mode()
            out[col] = out[col].fillna(mode.iloc[0] if len(mode) else "")
    return out


def prepare_cluster_features(df: pd.DataFrame, feature_columns: list[str] | None = None) -> tuple[pd.DataFrame, list[str]]:
    work = _coerce_numeric_columns(normalize_dataframe(df))
    preferred = feature_columns or DEFAULT_CLUSTER_FEATURES
    cols = _resolve_column_names(work, preferred)
    if len(cols) < 2:
        cols = _auto_numeric_features(work, limit=4)
    if len(cols) < 2:
        available = ", ".join(str(c) for c in list(work.columns)[:20])
        raise HTTPException(
            status_code=400,
            detail=f"特征列不足（需要至少 2 个数值列）。当前列: {available}",
        )

    data = _fill_missing(work[cols].copy())
    for c in cols:
        if not pd.api.types.is_numeric_dtype(data[c]):
            raise HTTPException(status_code=400, detail=f"聚类特征列「{c}」须为数值型")
    return data, cols


def _build_classification_target(work: pd.DataFrame, target_column: str) -> tuple[pd.Series, str, set[str]]:
    """构建分类标签；无 Profit 时自动回退到低价值订单等可计算标签。"""
    resolved = _resolve_target_column(work, target_column)
    want_profit = target_column.lower() == "profit" or resolved.lower() == "profit"

    if want_profit and "Profit" in work.columns and pd.api.types.is_numeric_dtype(work["Profit"]):
        return (work["Profit"] < 0).astype(int), "Profit < 0 为亏损订单", {"Profit"}

    if want_profit and "Sales" in work.columns and pd.api.types.is_numeric_dtype(work["Sales"]):
        sales = pd.to_numeric(work["Sales"], errors="coerce")
        threshold = float(sales.quantile(0.25))
        return (
            (sales < threshold).astype(int),
            f"销售额低于下四分位 ({threshold:.2f}) 为低价值订单",
            {"Sales", "Profit"},
        )

    if want_profit and "Promotion" in work.columns:
        promo = pd.to_numeric(work["Promotion"], errors="coerce").fillna(0)
        if promo.nunique(dropna=True) <= 2:
            return (promo > 0).astype(int), "促销标记为 1 的订单", {"Promotion", "Profit"}

    if resolved not in work.columns:
        available = ", ".join(str(c) for c in list(work.columns)[:20])
        raise HTTPException(
            status_code=400,
            detail=f"目标列「{target_column}」不存在，且无法推断替代标签。当前列: {available}",
        )

    y = work[resolved]
    if pd.api.types.is_numeric_dtype(y):
        threshold = float(y.median())
        return (
            (y < threshold).astype(int),
            f"{resolved} 低于中位数 ({threshold:.2f}) 为低值样本",
            {resolved},
        )
    if y.nunique(dropna=True) <= 10:
        top = y.mode().iloc[0] if len(y.mode()) else y.iloc[0]
        return (y == top).astype(int), f"{resolved} = {top} 为关注类别", {resolved}
    available = ", ".join(str(c) for c in list(work.columns)[:20])
    raise HTTPException(
        status_code=400,
        detail=f"目标列「{resolved}」不适合二分类。当前列: {available}",
    )


def prepare_supervised(
    df: pd.DataFrame,
    target_column: str,
    feature_columns: list[str] | None = None,
    for_classification: bool = True,
) -> tuple[pd.DataFrame, pd.Series, list[str], str | None]:
    work = _coerce_numeric_columns(normalize_dataframe(_fill_missing(df.copy())))
    label_desc: str | None = None

    if for_classification:
        y, label_desc, label_exclude = _build_classification_target(work, target_column)
        target_column = _resolve_target_column(work, target_column)
    else:
        target_column = _resolve_target_column(work, target_column)
        if target_column not in work.columns:
            available = ", ".join(str(c) for c in list(work.columns)[:20])
            raise HTTPException(
                status_code=400,
                detail=f"目标列「{target_column}」不存在。当前列: {available}",
            )
        y = work[target_column]
        if not pd.api.types.is_numeric_dtype(y):
            raise HTTPException(status_code=400, detail=f"目标列 {target_column} 须为数值型")

    exclude = {target_column, "Row ID", "Order ID", "Customer ID", "Product ID", "Postal Code"}
    if for_classification:
        exclude.update(label_exclude)
    exclude_lower = {x.lower() for x in exclude}

    if feature_columns:
        cat_cols = [c for c in _resolve_column_names(work, feature_columns) if c not in exclude]
    else:
        numeric = [
            c
            for c in work.select_dtypes(include="number").columns
            if c not in exclude and c.lower() not in exclude_lower
        ]
        categorical = [c for c in DEFAULT_CATEGORICAL if c in work.columns]
        cat_cols = list(dict.fromkeys(numeric + categorical))

    cat_cols = [c for c in cat_cols if c in work.columns and c != target_column]
    if not cat_cols:
        cat_cols = [c for c in _auto_numeric_features(work, limit=15) if c != target_column]

    if not cat_cols:
        available = ", ".join(str(c) for c in list(work.columns)[:20])
        raise HTTPException(status_code=400, detail=f"无可用特征列。当前列: {available}")

    X = work[cat_cols].copy()
    cat_names = [c for c in X.columns if not pd.api.types.is_numeric_dtype(X[c])]
    if cat_names:
        X = pd.get_dummies(X, columns=cat_names, drop_first=True)
    if len(X.columns) > MAX_FEATURES:
        X = X.iloc[:, :MAX_FEATURES]

    mask = y.notna()
    X = X.loc[mask]
    y = y.loc[mask]
    return X, y, list(X.columns), label_desc
