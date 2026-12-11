
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None

    start_at: datetime
    end_at: datetime

    timezone: str = Field(min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=500)

    recurrence_rules: list[str] | None = None

    @field_validator("start_at", "end_at")
    @classmethod
    def validate_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Datetime must include timezone information")
        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Invalid IANA timezone")
        return value

    @model_validator(mode="after")
    def validate_event_time(self):
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be later than start_at")
        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None

    start_at: datetime | None = None
    end_at: datetime | None = None

    timezone: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=500)

    recurrence_rules: list[str] | None = None

    @field_validator("start_at", "end_at")
    @classmethod
    def validate_datetime(cls, value: datetime | None) -> datetime | None:
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError("Datetime must include timezone information")
        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError("Invalid IANA timezone")
        return value

    @model_validator(mode="after")
    def validate_non_nullable_fields(self):
        required_fields = {"title", "start_at", "end_at", "timezone"}

        for field in required_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    google_event_id: str | None
    calendar_id: str
    title: str
    description: str | None

    start_at: datetime
    end_at: datetime
    timezone: str
    location: str | None

    recurrence_rules: list[str] | None

    created_at: datetime
    updated_at: datetime
