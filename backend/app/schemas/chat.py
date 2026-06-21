from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class ChatAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: int | None = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    source: str
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        return _ensure_utc(value)


class ChatSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    status: str
    start_time: datetime
    updated_at: datetime
    messages: list[ChatMessageOut] = Field(default_factory=list)

    @field_validator("start_time", "updated_at")
    @classmethod
    def normalize_session_timestamp(cls, value: datetime) -> datetime:
        return _ensure_utc(value)


class ChatAskResponse(BaseModel):
    session_id: int
    answer: str
    answer_source: str
    disclaimer: str
    messages: list[ChatMessageOut]


class ChatSessionListResponse(BaseModel):
    total: int
    items: list[ChatSessionOut]
