from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class MeasurementCreate(BaseModel):
    """A CPU and memory reading submitted by a collector."""

    host_id: str = Field(min_length=1, max_length=255, examples=["my-pc"])
    cpu_percent: float = Field(ge=0, le=100, examples=[23.5])
    memory_percent: float = Field(ge=0, le=100, examples=[61.2])
    collected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When the measurement was collected.",
    )

    @field_validator("collected_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.utcoffset() is None:
            raise ValueError("collected_at must include a timezone")
        return value


class Measurement(MeasurementCreate):
    """A persisted measurement with its API-generated ID."""

    id: UUID
