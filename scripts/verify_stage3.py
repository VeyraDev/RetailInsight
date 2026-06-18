"""Stage 3 API 冒烟测试"""
import sys
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))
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


import migrate_stage2  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

migrate_stage2.migrate(migrate_stage2.DB)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def auth_headers() -> dict[str, str]:
    name = f"s3_{uuid.uuid4().hex[:6]}"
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

    r = client.post("/api/cleaning/run", headers=headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    assert r.status_code == 200, r.text
    print("清洗 OK")

    r = client.post("/api/ml/clustering", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
    })
    assert r.status_code == 200, r.text
    cluster = r.json()["data"]
    assert len(cluster["results"]) >= 2
    assert cluster["results"][0].get("pca", {}).get("points")
    print(f"聚类 OK algorithms={len(cluster['results'])}")

    r = client.post("/api/ml/classification", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
    })
    assert r.status_code == 200, r.text
    cls = r.json()["data"]
    assert cls["results"][0].get("confusion_matrix")
    print(f"分类 OK f1={cls['results'][0]['metrics'].get('f1')}")

    r = client.post("/api/ml/regression", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
    })
    assert r.status_code == 200, r.text
    reg = r.json()["data"]
    assert reg["results"][0]["metrics"].get("r2") is not None
    print(f"回归 OK r2={reg['results'][0]['metrics'].get('r2')}")

    r = client.get("/api/ml/tasks", headers=headers, params={"dataset_id": ds_id})
    assert r.status_code == 200
    assert len(r.json()["data"]) >= 4
    print(f"ML 任务列表 OK count={len(r.json()['data'])}")

    r = client.get("/api/charts/templates", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["data"]) == 6
    print("图表模板 OK")

    r = client.post("/api/charts/generate", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
        "template_id": "region_bar",
    })
    assert r.status_code == 200, r.text
    chart_data = r.json()["data"]
    print(f"模板图表 OK categories={len(chart_data.get('categories', []))}")

    r = client.post("/api/charts/save", headers=headers, json={
        "dataset_id": ds_id,
        "chart_name": "测试图表",
        "chart_type": chart_data["chart_type"],
        "config": {"template_id": "region_bar", "source": "processed"},
        "chart_data": chart_data,
    })
    assert r.status_code == 200, r.text
    chart_id = r.json()["data"]["id"]
    print(f"保存图表 OK id={chart_id}")

    r = client.get(f"/api/charts/{chart_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["data"]["chart_name"] == "测试图表"
    print("加载图表 OK")

    r = client.get("/api/logs", headers=headers)
    assert r.status_code == 200
    types = {x["action_type"] for x in r.json()["data"]}
    assert "ml" in types
    print(f"操作日志 OK types={types}")

    print("Stage 3 后端验收通过")


if __name__ == "__main__":
    main()
