import numpy as np
import pandas as pd
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.datasets.loader import load_dataframe
from app.datasets.repository import DatasetRepository
from app.statistics.schemas import (
    CorrelationRequest,
    DatasetSourceRequest,
    FrequencyRequest,
    GroupByRequest,
    PivotRequest,
)


class StatisticsService:
    def __init__(self, db: Session):
        self.db = db
        self.dataset_repo = DatasetRepository(db)

    def _load(self, dataset_id: int, user_id: int, source: str) -> pd.DataFrame:
        ds = self.dataset_repo.get_by_id(dataset_id, user_id)
        if ds is None:
            raise HTTPException(status_code=404, detail="数据集不存在")
        if source == "processed" and not ds.processed_path:
            raise HTTPException(status_code=400, detail="尚无清洗后数据")
        return load_dataframe(ds, source)

    def describe(self, body: DatasetSourceRequest, user_id: int) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        numeric = df.select_dtypes(include=[np.number])
        if numeric.empty:
            return {"columns": [], "stats": {}}
        desc = numeric.describe().round(4)
        return {
            "columns": list(desc.columns),
            "stats": {idx: desc.loc[idx].to_dict() for idx in desc.index},
        }

    def frequency(self, body: FrequencyRequest, user_id: int) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        if body.column not in df.columns:
            raise HTTPException(status_code=400, detail=f"列不存在: {body.column}")
        vc = df[body.column].value_counts().head(body.top_n)
        return {
            "column": body.column,
            "categories": [str(k) for k in vc.index.tolist()],
            "counts": [int(v) for v in vc.values.tolist()],
        }

    def groupby(self, body: GroupByRequest, user_id: int) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        for col in (body.group_column, body.value_column):
            if col not in df.columns:
                raise HTTPException(status_code=400, detail=f"列不存在: {col}")
        grouped = df.groupby(body.group_column)[body.value_column]
        agg = body.agg.lower()
        if agg == "sum":
            result = grouped.sum()
        elif agg == "mean":
            result = grouped.mean()
        elif agg == "count":
            result = grouped.count()
        elif agg == "max":
            result = grouped.max()
        elif agg == "min":
            result = grouped.min()
        else:
            raise HTTPException(status_code=400, detail=f"不支持的聚合: {body.agg}")
        result = result.reset_index()
        return {
            "group_column": body.group_column,
            "value_column": body.value_column,
            "agg": body.agg,
            "categories": [str(v) for v in result[body.group_column].tolist()],
            "values": [float(v) if pd.notna(v) else 0.0 for v in result[body.value_column].tolist()],
        }

    def correlation(self, body: CorrelationRequest, user_id: int) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        if body.columns:
            cols = [c for c in body.columns if c in df.columns]
        else:
            cols = list(df.select_dtypes(include=[np.number]).columns)
        cols = cols[: body.max_columns]
        if len(cols) < 2:
            raise HTTPException(status_code=400, detail="至少需要 2 个数值列")
        corr = df[cols].corr().round(4)
        return {
            "columns": cols,
            "matrix": corr.values.tolist(),
        }

    def pivot(self, body: PivotRequest, user_id: int) -> dict:
        df = self._load(body.dataset_id, user_id, body.source)
        for col in (body.index, body.columns, body.values):
            if col not in df.columns:
                raise HTTPException(status_code=400, detail=f"列不存在: {col}")
        pt = pd.pivot_table(
            df,
            index=body.index,
            columns=body.columns,
            values=body.values,
            aggfunc=body.aggfunc,
            fill_value=0,
        )
        return {
            "index": [str(i) for i in pt.index.tolist()],
            "columns": [str(c) for c in pt.columns.tolist()],
            "data": pt.values.tolist(),
        }
