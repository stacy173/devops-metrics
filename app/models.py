from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Float, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class MeasurementRecord(Base):
    """Database representation of one host measurement."""

    __tablename__ = "measurements"
    __table_args__ = (
        CheckConstraint("cpu_percent >= 0 AND cpu_percent <= 100", name="ck_measurements_cpu_percent"),
        CheckConstraint("memory_percent >= 0 AND memory_percent <= 100", name="ck_measurements_memory_percent"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    # The collector calls this host_id; the database column describes its meaning.
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    memory_percent: Mapped[float] = mapped_column(Float, nullable=False)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
