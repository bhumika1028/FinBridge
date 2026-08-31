import pytest
from fastapi.testclient import TestClient
from api.app import fastapi_app

client = TestClient(fastapi_app)


def test_api_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert "version" in data


def test_api_unauthorized_without_token():
    response = client.get("/insights")
    assert response.status_code == 401
    assert "Missing or malformed Authorization header" in response.json()["detail"]


def test_api_unauthorized_with_invalid_token():
    response = client.get("/insights", headers={"Authorization": "Bearer invalid_fake_token_123"})
    assert response.status_code == 401
    assert "Invalid or expired API token" in response.json()["detail"]


def test_api_public_demo_sandbox():
    response = client.get("/demo/sample-data")
    assert response.status_code == 200
    payload = response.json()
    assert "persona" in payload
    assert "sample_analytics" in payload
    assert "risk_score" in payload["sample_analytics"]
