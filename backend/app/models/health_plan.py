import json
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class HealthPlan(Base):
    __tablename__ = "health_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(128), default="个性化健康计划")
    plan_content: Mapped[str] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(String(512))
    diet_advice_json: Mapped[str | None] = mapped_column("diet_advice", Text)
    exercise_plan_json: Mapped[str | None] = mapped_column("exercise_plan", Text)
    sleep_plan_json: Mapped[str | None] = mapped_column("sleep_plan", Text)
    generation_source: Mapped[str] = mapped_column(String(16), default="unknown")
    model_name: Mapped[str | None] = mapped_column(String(64))
    degraded_reason: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="health_plans")
    tasks = relationship("HealthTask", back_populates="plan", cascade="all, delete-orphan")

    @staticmethod
    def _loads_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            return []
        if not isinstance(value, list):
            return []
        return [str(item) for item in value]

    @property
    def diet_advice(self) -> list[str]:
        return self._loads_list(self.diet_advice_json)

    @property
    def exercise_plan(self) -> list[str]:
        return self._loads_list(self.exercise_plan_json)

    @property
    def sleep_plan(self) -> list[str]:
        return self._loads_list(self.sleep_plan_json)


class HealthTask(Base):
    __tablename__ = "health_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("health_plans.id", ondelete="CASCADE"), index=True)
    task_name: Mapped[str] = mapped_column(String(128))
    task_type: Mapped[str] = mapped_column(String(32))
    description: Mapped[str | None] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    due_date: Mapped[date | None] = mapped_column(Date)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    plan = relationship("HealthPlan", back_populates="tasks")
