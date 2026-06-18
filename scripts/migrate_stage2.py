"""Stage 2 数据库增量迁移（SQLite）"""
import sqlite3
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
DB = BACKEND / "retailinsight.db"


def column_exists(conn: sqlite3.Connection, table: str, col: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(r[1] == col for r in rows)


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def migrate(db_path: Path = DB) -> None:
    if not db_path.exists():
        print(f"数据库不存在，将在启动时 create_all: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    try:
        for col, ddl in [
            ("version", "ALTER TABLE cleaning_tasks ADD COLUMN version INTEGER NOT NULL DEFAULT 0"),
            ("before_quality", "ALTER TABLE cleaning_tasks ADD COLUMN before_quality REAL NOT NULL DEFAULT 0"),
            ("after_quality", "ALTER TABLE cleaning_tasks ADD COLUMN after_quality REAL NOT NULL DEFAULT 0"),
        ]:
            if not column_exists(conn, "cleaning_tasks", col):
                conn.execute(ddl)
                print(f"已添加 cleaning_tasks.{col}")

        if not table_exists(conn, "cleaning_templates"):
            conn.execute(
                """
                CREATE TABLE cleaning_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    operations_json TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX ix_cleaning_templates_user_id ON cleaning_templates (user_id)")
            print("已创建 cleaning_templates 表")

        conn.commit()
        print("Stage 2 迁移完成")
    finally:
        conn.close()


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DB
    migrate(path)
