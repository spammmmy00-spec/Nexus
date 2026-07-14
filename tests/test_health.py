def test_health_ok_no_auth_required(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in {"ok", "degraded", "down"}
    names = {c["name"] for c in data["components"]}
    assert "api" in names
    assert "database" in names
    assert "provider:mediatel" in names
