import pytest


@pytest.fixture(autouse=True)
def isolated_auth_settings(monkeypatch):
    for name in ("APP_ENV", "FRONTEND_ORIGINS", "SESSION_TTL_SECONDS"):
        monkeypatch.delenv(name, raising=False)
