from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_liveness_endpoint():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}

def test_api_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["service"] == "bazarnet-api"
