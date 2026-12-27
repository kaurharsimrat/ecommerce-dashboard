import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app as dashboard  # noqa: E402

client = dashboard.app.test_client()


def test_data_is_clean():
    df = dashboard.DATA
    assert not df.duplicated().any()
    assert (df["quantity"] > 0).all()
    assert df["region"].notna().all()
    assert df["category"].nunique() == 6


def test_category_totals_match_kpi():
    data = client.get("/api/dashboard").get_json()
    total = sum(c["revenue"] for c in data["categories"])
    assert abs(total - data["kpis"]["revenue"]) < 1
    assert abs(sum(m["revenue"] for m in data["monthly"]) - total) < 1


def test_filters():
    data = client.get("/api/dashboard?category=Books&start=2025-01-01&end=2025-12-31").get_json()
    assert [c["category"] for c in data["categories"]] == ["Books"]
    assert len(data["monthly"]) == 12
    assert data["previous"] is not None


def test_bad_dates():
    assert client.get("/api/dashboard?start=abc").status_code == 400
    assert client.get("/api/dashboard?start=2025-05-01&end=2025-01-01").status_code == 400


def test_empty_result():
    data = client.get("/api/dashboard?category=Nothing").get_json()
    assert data["kpis"]["orders"] == 0 and data["monthly"] == []


def test_export():
    res = client.get("/api/export?region=North")
    assert res.status_code == 200 and res.mimetype == "text/csv"
