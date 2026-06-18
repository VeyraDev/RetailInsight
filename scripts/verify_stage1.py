"""Stage 1 API 冒烟测试（使用 TestClient，无需外部启动服务）"""
import io
import sys
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

SAMPLE_CANDIDATES = [
    Path(__file__).resolve().parent.parent / "data" / "sample" / "superstore.csv",
    Path(__file__).resolve().parent.parent / "data" / "sample" / "Sample - Superstore.csv",
]


def find_sample() -> Path:
    for p in SAMPLE_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError(f"未找到示例 CSV，请放入 data/sample/superstore.csv")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.core.database import Base, engine  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import migrate_stage2  # noqa: E402

migrate_stage2.migrate(migrate_stage2.DB)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def auth_headers() -> dict[str, str]:
    name = f"s1_{uuid.uuid4().hex[:6]}"
    r = client.post("/api/auth/register", json={
        "username": name,
        "email": f"{name}@test.com",
        "password": "test1234",
    })
    assert r.status_code == 200, r.text
    token = r.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def main() -> None:
    try:
        sample = find_sample()
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    headers = auth_headers()
    print("认证 OK")

    with open(sample, "rb") as f:
        r = client.post(
            "/api/datasets/upload",
            headers=headers,
            files={"file": ("superstore.csv", f, "text/csv")},
        )
    assert r.status_code == 200, r.text
    ds = r.json()["data"]
    ds_id = ds["id"]
    assert ds["row_count"] > 0
    print(f"上传 OK id={ds_id} rows={ds['row_count']}")

    r = client.get(f"/api/datasets/{ds_id}/preview?page=1&source=original", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["data"]["rows"]) > 0
    print("预览 OK")

    r = client.post("/api/cleaning/run", headers=headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    assert r.status_code == 200, r.text
    clean_data = r.json()["data"]
    assert clean_data.get("version", 1) == 1
    print(f"清洗 OK after_rows={clean_data['after_rows']} version={clean_data.get('version', 1)}")

    r = client.post("/api/charts/generate", headers=headers, json={
        "dataset_id": ds_id,
        "chart_type": "bar",
        "source": "processed",
        "group_column": "Region",
        "value_column": "Sales",
        "agg": "sum",
    })
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]["categories"]) > 0
    print(f"图表 OK categories={r.json()['data']['categories']}")

    r = client.get(f"/api/export/cleaned/{ds_id}", headers=headers)
    assert r.status_code == 200
    assert len(r.content) > 100
    print(f"导出 OK bytes={len(r.content)}")

    print("Stage 1 后端验收通过")


if __name__ == "__main__":
    main()
