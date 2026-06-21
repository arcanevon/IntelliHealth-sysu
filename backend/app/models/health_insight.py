import json
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class HealthInsight(Base):
    __tablename__ = "health_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    period_days: Mapped[int] = mapped_column(Integer, default=7)
    data_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    summary: Mapped[str] = mapped_column(Text)
    metrics_json: Mapped[str] = mapped_column(Text)
    generation_source: Mapped[str] = mapped_column(String(16), default="unknown")
    model_name: Mapped[str | None] = mapped_column(String(64))
    degraded_reason: Mapped[str | None] = mapped_column(String(32))
    data_cutoff_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    user = relationship("User", back_populates="health_insights")

    @property
    def metrics(self) -> list[dict]:
        try:
            value = json.loads(self.metrics_json)
        except (TypeError, json.JSONDecodeError):
            return []
        return value if isinstance(value, list) else []
