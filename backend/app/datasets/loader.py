import json
from pathlib import Path

import pandas as pd

from app.models.dataset import Dataset

CSV_ENCODINGS = ("utf-8-sig", "utf-8", "gbk", "gb18030", "latin-1", "cp1252")


class DatasetFileNotFoundError(Exception):
    """数据库记录存在，但磁盘上的数据文件已被删除或移动。"""

    def __init__(self, path: Path, source: str = "original"):
        self.path = path
        self.source = source
        label = "清洗后" if source == "processed" else "原始"
        super().__init__(f"{label}数据文件已丢失，请重新上传该数据集（路径不存在）")


def read_csv_file(path: Path) -> pd.DataFrame:
    last_err: Exception | None = None
    for enc in CSV_ENCODINGS:
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError as e:
            last_err = e
    raise ValueError(f"无法识别 CSV 编码: {last_err}")


def load_dataframe(dataset: Dataset, source: str = "original") -> pd.DataFrame:
    if source == "processed" and dataset.processed_path:
        path = Path(dataset.processed_path)
    else:
        path = Path(dataset.file_path)
    if not path.exists():
        raise DatasetFileNotFoundError(path, source)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = read_csv_file(path)
    return _normalize_columns(df)


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lstrip("\ufeff") for c in df.columns]
    return df


def dataframe_to_records(df: pd.DataFrame) -> list[dict]:
    """将 DataFrame 转为 JSON 安全记录（NaN/NaT → null）。"""
    if df.empty:
        return []
    return json.loads(df.to_json(orient="records", date_format="iso"))


def save_dataframe(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
