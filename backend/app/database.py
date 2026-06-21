from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

settings = get_settings()
database_url = settings.database_connection_url
if database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    pool_kwargs = (
        {"poolclass": StaticPool}
        if database_url.endswith(":memory:") or database_url.endswith("/:memory:")
        else {}
    )
    engine = create_engine(database_url, connect_args=connect_args, **pool_kwargs)
else:
    engine = create_engine(database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401
    from app.schema_upgrade import apply_compat_schema_upgrades

    Base.metadata.create_all(bind=engine)
    apply_compat_schema_upgrades(engine)
