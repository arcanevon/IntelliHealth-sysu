from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HealthDataCreate(BaseModel):
    data_type: str
    value: float
    unit: str | None = None
    record_time: datetime
    note: str | None = None


class HealthDataUpdate(BaseModel):
    value: float | None = None
    unit: str | None = None
    record_time: datetime | None = None
    note: str | None = None


class HealthDataBatchCreate(BaseModel):
    records: list[HealthDataCreate] = Field(min_length=1, max_length=20)


class HealthDataOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    data_type: str
    value: float
    unit: str
    record_time: datetime
    source: str
    note: str | None
    created_at: datetime


class HealthDataListResponse(BaseModel):
    total: int
    items: list[HealthDataOut]


class HealthDataBatchOut(BaseModel):
    total: int
    items: list[HealthDataOut]


class ImportResult(BaseModel):
    success_count: int
    failure_count: int
    message: str
    errors: list[str] = Field(default_factory=list)


class DashboardSeriesPoint(BaseModel):
    date: str
    value: float


class DashboardChart(BaseModel):
    data_type: str
    label: str
    unit: str
    chart_type: str
    series: list[DashboardSeriesPoint]


class DashboardOut(BaseModel):
    charts: list[DashboardChart]
    alerts: list[str]
    latest_summary: dict[str, float | None]


class HealthMetricInsight(BaseModel):
    data_type: str
    label: str
    latest_value: float
    unit: str
    trend: str
    status: str
    analysis: str


class HealthInsightOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    period_days: int
    summary: str
    metrics: list[HealthMetricInsight] = Field(default_factory=list)
    generation_source: str
    model_name: str | None
    degraded_reason: str | None
    data_cutoff_at: datetime
    created_at: datetime

    @field_validator("data_cutoff_at", "created_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
