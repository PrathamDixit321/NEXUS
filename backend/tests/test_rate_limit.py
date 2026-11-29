from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.main import app


def test_login_rate_limit_returns_retry_after(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_login_per_minute", 1)
    rate_limiter.reset()

    with TestClient(app) as client:
        first_response = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@nexus.ai", "password": "incorrect-password"},
        )
        second_response = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@nexus.ai", "password": "incorrect-password"},
        )

    assert first_response.status_code == 401
    assert second_response.status_code == 429
    assert int(second_response.headers["retry-after"]) > 0
    rate_limiter.reset()
