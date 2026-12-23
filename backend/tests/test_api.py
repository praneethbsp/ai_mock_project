from fastapi.testclient import TestClient

from backend.app.main import app


def test_health():
    with TestClient(app) as client:
        r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["docs_indexed"] == 4


def test_index_served_no_cache():
    with TestClient(app) as client:
        r = client.get("/")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-cache"
