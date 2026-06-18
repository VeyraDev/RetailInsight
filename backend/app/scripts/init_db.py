"""初始化数据库表与存储目录。"""

from app.core.config import get_settings
from app.core.database import Base, engine
from app.models import (  # noqa: F401 — 注册 ORM 映射
    AnalysisTask,
    Chart,
    CleaningRule,
    CleaningTask,
    CleaningTemplate,
    Dataset,
    DatasetColumn,
    ExportRecord,
    OperationLog,
    User,
)


def init_database() -> None:
    settings = get_settings()
    settings.ensure_storage_dirs()
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成。")
    print(f"存储目录: uploads, processed, exports, reports")


if __name__ == "__main__":
    init_database()
