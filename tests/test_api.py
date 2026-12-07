import pytest
from fastapi.testclient import TestClient

from sensor_api.main import app, reset_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_store():
    reset_store()


def post(sensor_id, value, unit):
    return client.post(
        "/readings", json={"sensor_id": sensor_id, "value": value, "unit": unit}
    )


def test_A1_post_stores_reading_with_id_1():
    resp = post("t1", 21.5, "C")
    assert resp.status_code == 201
    assert resp.json() == {"id": 1, "sensor_id": "t1", "value": 21.5, "unit": "C"}
    assert client.get("/readings").json() == [resp.json()]


def test_A2_unit_F_rejected():
    assert post("t1", 21.5, "F").status_code == 422


def test_A3_missing_value_rejected():
    resp = client.post("/readings", json={"sensor_id": "t1", "unit": "C"})
    assert resp.status_code == 422


def test_A4_value_5000_rejected():
    assert post("t1", 5000, "C").status_code == 422


def test_A5_filter_by_sensor_id():
    post("t1", 21.5, "C")
    post("h1", 40, "%")
    post("t1", 22.5, "C")
    readings = client.get("/readings", params={"sensor_id": "t1"}).json()
    assert [r["value"] for r in readings] == [21.5, 22.5]


def test_A6_stats_count_min_max_mean():
    for v in (20, 22, 27):
        post("t1", v, "C")
    stats = client.get("/stats/t1").json()
    assert stats["count"] == 3
    assert stats["min"] == 20
    assert stats["max"] == 27
    assert stats["mean"] == 23.0


def test_A7_unknown_sensor_stats_404():
    assert client.get("/stats/nope").status_code == 404


def test_A8_dashboard_escapes_html():
    post("<b>x</b>", 1, "V")
    page = client.get("/").text
    assert "&lt;b&gt;x&lt;/b&gt;" in page
    assert "<b>x</b>" not in page
