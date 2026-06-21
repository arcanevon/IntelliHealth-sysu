import logging

from sqlalchemy import Engine, inspect, text

logger = logging.getLogger(__name__)

_COLUMN_UPGRADES: dict[str, dict[str, str]] = {
    "alert_records": {
        "health_data_id": "INTEGER NULL",
    },
    "health_plans": {
        "generation_source": "VARCHAR(16) NOT NULL DEFAULT 'unknown'",
        "model_name": "VARCHAR(64) NULL",
        "degraded_reason": "VARCHAR(32) NULL",
    },
    "chat_messages": {
        "source": "VARCHAR(16) NOT NULL DEFAULT 'unknown'",
    },
}


def apply_compat_schema_upgrades(engine: Engine) -> None:
    """Add backward-compatible columns for databases created before P0 hardening."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, columns in _COLUMN_UPGRADES.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for column, definition in columns.items():
                if column in existing:
                    continue
                logger.info("Adding compatibility column %s.%s", table, column)
                connection.execute(
                    text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                )

    inspector = inspect(engine)
    if "alert_records" not in set(inspector.get_table_names()):
        return
    indexes = {index["name"] for index in inspector.get_indexes("alert_records")}
    if "ix_alert_records_health_data_id" not in indexes:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE UNIQUE INDEX ix_alert_records_health_data_id "
                    "ON alert_records (health_data_id)"
                )
            )
