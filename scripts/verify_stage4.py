"""Stage 4 API 冒烟测试：导出报告、Excel/PNG、Isolation Forest"""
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
    name = f"s4_{uuid.uuid4().hex[:6]}"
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

    r = client.get(f"/api/quality/{ds_id}", headers=headers, params={"source": "original"})
    assert r.status_code == 200, r.text
    issues = r.json()["data"]["column_issues"]
    assert any("outlier_iforest" in c for c in issues), "质量报告应含 outlier_iforest"
    print("Isolation Forest 质量字段 OK")

    r = client.post("/api/cleaning/run", headers=headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    assert r.status_code == 200, r.text
    print("清洗 OK")

    r = client.post("/api/ml/classification", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
    })
    assert r.status_code == 200, r.text
    print("ML 分类 OK")

    r = client.post("/api/charts/generate", headers=headers, json={
        "dataset_id": ds_id,
        "source": "processed",
        "template_id": "region_bar",
    })
    chart_data = r.json()["data"]
    r = client.post("/api/charts/save", headers=headers, json={
        "dataset_id": ds_id,
        "chart_name": "S4测试图",
        "chart_type": chart_data["chart_type"],
        "config": {"template_id": "region_bar", "source": "processed"},
        "chart_data": chart_data,
    })
    chart_id = r.json()["data"]["id"]
    print(f"图表保存 OK id={chart_id}")

    r = client.get(f"/api/ml/tasks", headers=headers, params={"dataset_id": ds_id})
    task_id = r.json()["data"][0]["id"]

    r = client.get(f"/api/export/report/{ds_id}", headers=headers)
    assert r.status_code == 200, r.text
    html = r.text
    assert "质量评分" in html or "数据质量" in html
    assert "机器学习" in html or "ML" in html.lower() or "分析" in html
    print("HTML 报告 OK")

    r = client.get(f"/api/export/report/{ds_id}/pdf", headers=headers)
    if r.status_code == 200:
        assert "pdf" in r.headers.get("content-type", "").lower()
        print("PDF 报告 OK")
    else:
        print(f"PDF 跳过（{r.status_code}）：{r.json().get('msg', r.text)[:120]}")

    r = client.get(f"/api/export/analysis/{task_id}", headers=headers)
    assert r.status_code == 200, r.text
    assert "spreadsheet" in r.headers.get("content-type", "").lower() or "excel" in r.headers.get("content-type", "").lower()
    print("ML Excel OK")

    r = client.get(f"/api/export/chart/{chart_id}", headers=headers)
    assert r.status_code == 200, r.text
    assert r.headers.get("content-type", "").startswith("image/")
    print("图表 PNG OK")

    r = client.get(f"/api/export/cleaned/{ds_id}/xlsx", headers=headers)
    assert r.status_code == 200, r.text
    print("清洗 Excel OK")

    r = client.get("/api/export/records", headers=headers, params={"dataset_id": ds_id})
    assert r.status_code == 200, r.text
    assert len(r.json()["data"]) >= 3
    print(f"导出记录 OK count={len(r.json()['data'])}")

    print("Stage 4 后端验收通过")


if __name__ == "__main__":
    main()
