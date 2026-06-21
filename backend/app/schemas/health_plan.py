from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class HealthTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_id: int
    task_name: str
    task_type: str
    description: str | None
    status: str
    due_date: date | None
    completed_at: datetime | None

    @field_validator("completed_at")
    @classmethod
    def normalize_completed_at(cls, value: datetime | None) -> datetime | None:
        return _ensure_utc(value)


class HealthPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    plan_content: str
    summary: str | None
    diet_advice: list[str] = Field(default_factory=list)
    exercise_plan: list[str] = Field(default_factory=list)
    sleep_plan: list[str] = Field(default_factory=list)
    generation_source: str
    model_name: str | None
    degraded_reason: str | None
    created_at: datetime
    tasks: list[HealthTaskOut] = Field(default_factory=list)

    @field_validator("created_at")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        normalized = _ensure_utc(value)
        if normalized is None:
            raise ValueError("created_at is required")
        return normalized


class HealthPlanListResponse(BaseModel):
    total: int
    items: list[HealthPlanOut]


class TaskStatusUpdate(BaseModel):
    status: str
