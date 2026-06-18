import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "sample" / "superstore.csv"
if not SAMPLE.exists():
    SAMPLE = Path(__file__).resolve().parents[2] / "data" / "sample" / "Sample - Superstore.csv"


@pytest.fixture
def auth_headers():
    name = f"exp_{uuid.uuid4().hex[:6]}"
    r = client.post("/api/auth/register", json={
        "username": name,
        "email": f"{name}@test.com",
        "password": "test1234",
    })
    token = r.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.skipif(not SAMPLE.exists(), reason="缺少示例 CSV")
def test_export_html_report(auth_headers):
    with open(SAMPLE, "rb") as f:
        r = client.post(
            "/api/datasets/upload",
            headers=auth_headers,
            files={"file": ("superstore.csv", f, "text/csv")},
        )
    ds_id = r.json()["data"]["id"]
    client.post("/api/cleaning/run", headers=auth_headers, json={
        "dataset_id": ds_id,
        "operations": [{"type": "drop_duplicates"}],
    })
    r = client.get(f"/api/export/report/{ds_id}", headers=auth_headers)
    assert r.status_code == 200
    assert "html" in r.headers.get("content-type", "").lower() or "<html" in r.text.lower()
