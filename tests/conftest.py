import pytest


@pytest.fixture(autouse=True)
def isolated_auth_settings(monkeypatch):
    for name in ("DATABASE_URL", "APP_ENV", "FRONTEND_ORIGINS", "SESSION_TTL_SECONDS"):
        monkeypatch.delenv(name, raising=False)


def pytest_generate_tests(metafunc):
    import os
    fixtures = {"test_integration": "group", "test_regression": "group", "test_duplicates": "group", "test_api_runner": "group",
                "test_workspace": "group", "test_auth": "admin"}
    fixture = fixtures.get(metafunc.module.__name__.split(".")[-1])
    if os.getenv("TEST_DATABASE_URL") and fixture in metafunc.fixturenames:
        metafunc.parametrize(fixture, [False, True], indirect=True, ids=["sqlite", "postgres"])


@pytest.fixture
def pg():
    import os
    import secrets
    from alembic import command
    from alembic.config import Config
    from backend.database import postgres_engine

    if not os.getenv("TEST_DATABASE_URL"):
        if os.getenv("TF_CI"):
            pytest.fail("CI requires its own PostgreSQL test database")
        pytest.skip("Requires isolated PostgreSQL")
    root = postgres_engine(os.environ["TEST_DATABASE_URL"])
    if root.url.database != "testflow_v13_test" or root.url.host not in ("localhost", "127.0.0.1") or root.url.query:
        pytest.fail("Expected local testflow_v13_test")
    schema = "tf_" + secrets.token_hex(8)
    engine = postgres_engine(root.url.update_query_dict({"options": "-csearch_path=" + schema}))
    with root.begin() as conn:
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    try:
        cfg = Config("alembic.ini")
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
        yield engine
    finally:
        engine.dispose()
        with root.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        root.dispose()
