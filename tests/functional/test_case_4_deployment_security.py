from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, text

from app.core.config import BACKEND_ROOT, ENV_FILE, Settings
from app.schema_upgrade import apply_compat_schema_upgrades


def production_settings(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "APP_DEBUG": False,
        "secret_key": "a-strong-production-secret-key-123456789",
        "cors_origins": "https://app.example.com",
        "allowed_hosts": "api.example.com",
        "llm_provider": "mock",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_rejects_debug_mode() -> None:
    with pytest.raises(ValidationError, match="APP_DEBUG must be false"):
        production_settings(APP_DEBUG=True)


def test_production_rejects_default_secret() -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        production_settings(secret_key="dev-secret-change-in-production")


def test_production_rejects_wildcard_cors_and_hosts() -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        production_settings(cors_origins="*")
    with pytest.raises(ValidationError, match="ALLOWED_HOSTS"):
        production_settings(allowed_hosts="*")


def test_production_requires_glm_key_and_disables_docs() -> None:
    with pytest.raises(ValidationError, match="ZHIPU_API_KEY"):
        production_settings(llm_provider="zhipu", zhipu_api_key="")

    settings = production_settings(enable_api_docs=True)
    assert settings.api_docs_enabled is False


def test_runtime_paths_do_not_depend_on_working_directory() -> None:
    assert Path(Settings.model_config["env_file"]) == ENV_FILE
    assert ENV_FILE == BACKEND_ROOT / ".env"

    settings = Settings(
        _env_file=None,
        database_url="sqlite:///./health_manager.db",
    )
    assert settings.database_connection_url == (
        f"sqlite:///{(BACKEND_ROOT / 'health_manager.db').as_posix()}"
    )


def test_railway_mysql_url_uses_pymysql_driver() -> None:
    settings = Settings(
        _env_file=None,
        database_url="mysql://user:password@mysql.railway.internal:3306/railway",
    )

    assert settings.database_connection_url == (
        "mysql+pymysql://user:password@mysql.railway.internal:3306/railway"
    )


def test_compat_schema_upgrade_is_idempotent(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alert_records (id INTEGER PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE health_plans (id INTEGER PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE chat_messages (id INTEGER PRIMARY KEY)"))

    apply_compat_schema_upgrades(engine)
    apply_compat_schema_upgrades(engine)

    inspector = inspect(engine)
    assert "health_data_id" in {
        column["name"] for column in inspector.get_columns("alert_records")
    }
    assert {"generation_source", "model_name", "degraded_reason"} <= {
        column["name"] for column in inspector.get_columns("health_plans")
    }
    assert "source" in {
        column["name"] for column in inspector.get_columns("chat_messages")
    }
    indexes = {
        index["name"]: index for index in inspector.get_indexes("alert_records")
    }
    assert bool(indexes["ix_alert_records_health_data_id"]["unique"]) is True
