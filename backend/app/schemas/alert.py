from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AlertCreate(BaseModel):
    alert_type: str = Field(max_length=64)
    alert_level: str = Field(default="warning", max_length=16)
    message: str
    data_type: str | None = None
    data_value: float | None = None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    health_data_id: int | None
    alert_type: str
    alert_level: str
    message: str
    data_type: str | None
    data_value: float | None
    is_read: bool
    created_at: datetime


class AlertListResponse(BaseModel):
    total: int
    items: list[AlertOut]


class AlertStatsOut(BaseModel):
    total: int
    unread: int
    warning_count: int
    critical_count: int
