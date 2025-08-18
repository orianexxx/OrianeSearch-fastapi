from fastapi.testclient import TestClient
from main import app


def test_health_ready_endpoints():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json().get("status") == "healthy"

    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json().get("ready") is True
