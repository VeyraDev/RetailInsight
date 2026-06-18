"""Stage 0 验收脚本"""
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"


def run(cmd: list[str], cwd: Path) -> None:
    print(f">>> {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)


def main() -> None:
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], BACKEND)
    run([sys.executable, "-m", "app.scripts.init_db"], BACKEND)

    # 验证表创建
    sys.path.insert(0, str(BACKEND))
    from sqlalchemy import inspect
    from app.core.database import engine

    tables = sorted(inspect(engine).get_table_names())
    expected = sorted([
        "analysis_tasks", "charts", "cleaning_rules", "cleaning_tasks",
        "dataset_columns", "datasets", "export_records", "operation_logs", "users",
    ])
    assert tables == expected, f"表不匹配: {tables}"
    print(f"数据库表验证通过: {len(tables)} 张")

    # 验证 auth service
    from app.core.database import SessionLocal
    from app.auth.service import AuthService

    db = SessionLocal()
    try:
        svc = AuthService(db)
        import uuid
        name = f"test_{uuid.uuid4().hex[:8]}"
        r = svc.register(name, f"{name}@test.com", "test1234")
        assert r.access_token
        r2 = svc.login(name, "test1234")
        assert r2.user_id == r.user_id
        profile = svc.get_profile(r.user_id)
        assert profile.username == name
        print("认证服务验证通过")
    finally:
        db.close()

    print("Stage 0 后端验收通过")


if __name__ == "__main__":
    main()
