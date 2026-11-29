from fastapi.testclient import TestClient

from app.main import app


def test_health_check_returns_service_status() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "healthy",
        "storage": "healthy",
        "service": "Nexus API",
        "version": "0.1.0",
    }


def test_readiness_check_confirms_dependencies_are_available() -> None:
    client = TestClient(app)

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == "healthy"
    assert response.json()["storage"] == "healthy"


def test_metrics_exposes_prometheus_compatible_payload_and_request_id() -> None:
    client = TestClient(app)

    response = client.get("/metrics", headers={"X-Request-ID": "metrics-check"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "metrics-check"
    assert response.headers["content-type"].startswith("text/plain; version=0.0.4")
    assert "nexus_up 1" in response.text
    assert "nexus_http_requests_total" in response.text
