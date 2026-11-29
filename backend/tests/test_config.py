import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_development_secrets() -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(app_env="production", debug=False)


def test_production_accepts_explicit_secure_configuration() -> None:
    settings = Settings(
        app_env="production",
        debug=False,
        secret_key="a" * 32,
        system_api_key="b" * 32,
        cors_origins="https://nexus.example.com",
        trusted_hosts="nexus.example.com",
    )

    assert settings.is_production is True
    assert settings.trusted_host_list == ["nexus.example.com"]
