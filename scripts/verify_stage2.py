"""Stage 2 API 冒烟测试"""
import sys
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

SAMPLE_CANDIDATES = [
    Path(__file__).resolve().parent.parent / "data" / "sample" / "superstore.csv",
    Path(__file__).resolve().parent.parent / "data" / "sample" / "Sample - Superstore.csv",
]


def find_sample() -> Path:
    for p in SAMPLE_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("未找到示例 CSV")


from fastapi.testclient import TestClient  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

# 确保 Stage 2 列与表存在（create_all 不会 ALTER 已有表）
import migrate_stage2  # noqa: E402

migrate_stage2.migrate(migrate_stage2.DB)

Base.metadata.create_all(bind=engine)
client = TestClient(app)


def auth_headers() -> dict[str, str]:
    name = f"s2_{uuid.uuid4().hex[:6]}"
    r = client.post("/api/auth/register", json={
        "username": name,
        "email": f"{name}@test.com",
        "password": "test1234",
    })
    token = r.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def main() -> None:
    sample = find_sample()
    headers = auth_headers()
    print("认证 OK")

    with open(sample, "rb") as f:
        r = client.post(
            "/api/datasets/upload",
            headers=headers,
            files={"file": ("superstore.csv", f, "text/csv")},
        )
    assert r.status_code == 200, r.text
    ds_id = r.json()["data"]["id"]
    print(f"上传 OK id={ds_id}")

    r = client.post("/api/quality/check", headers=headers, json={"dataset_id": ds_id, "source": "original"})
    assert r.status_code == 200, r.text
    q = r.json()["data"]
    assert "quality_score" in q and q["column_issues"]
    print(f"质量检测 OK score={q['quality_score']}")

    r = client.post("/api/cleaning/run", headers=headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    assert r.status_code == 200, r.text
    assert r.json()["data"]["version"] == 1
    print("清洗 v1 OK")

    r = client.post("/api/cleaning/run", headers=headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    assert r.status_code == 200, r.text
    assert r.json()["data"]["version"] == 2
    print("清洗 v2 OK")

    r = client.get(f"/api/cleaning/versions/{ds_id}", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["data"]) >= 2
    print("版本列表 OK")

    r = client.post("/api/cleaning/rollback", headers=headers, json={"dataset_id": ds_id, "version": 1})
    assert r.status_code == 200
    assert r.json()["data"]["current_version"] == 1
    print("回滚 OK")

    r = client.post("/api/statistics/groupby", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
        "group_column": "Region",
        "value_column": "Sales",
        "agg": "sum",
    })
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]["categories"]) > 0
    print(f"分组聚合 OK categories={r.json()['data']['categories']}")

    r = client.post("/api/statistics/correlation", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
    })
    assert r.status_code == 200
    print("相关矩阵 OK")

    r = client.get("/api/logs", headers=headers)
    assert r.status_code == 200
    logs = r.json()["data"]
    types = {x["action_type"] for x in logs}
    assert "upload" in types and "clean" in types
    print(f"操作日志 OK count={len(logs)} types={types}")

    print("Stage 2 后端验收通过")


if __name__ == "__main__":
    main()
