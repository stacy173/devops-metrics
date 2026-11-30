from __future__ import annotations

from fastapi import FastAPI, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from uuid import uuid4

from app.db import SessionLocal
from app.models import MeasurementRecord
from app.schemas import Measurement, MeasurementCreate


app = FastAPI(
    title="devops-metrics API",
    description="Collect and retrieve computer performance measurements.",
    version="0.2.0",
)


def to_response(record: MeasurementRecord) -> Measurement:
    """Map the database hostname column back to the collector's host_id field."""
    return Measurement(
        id=record.id,
        host_id=record.hostname,
        cpu_percent=record.cpu_percent,
        memory_percent=record.memory_percent,
        collected_at=record.collected_at,
    )


@app.get("/health", tags=["health"], summary="Check that the API is running")
def health_check() -> dict[str, str]:
    """Return success when the API process is running."""
    return {"status": "ok"}


@app.get("/ready", tags=["health"], summary="Check whether the API is ready")
def readiness_check() -> dict[str, str]:
    """Report ready only when PostgreSQL accepts a query."""
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc
    return {"status": "ready"}


@app.post(
    "/measurements",
    response_model=Measurement,
    status_code=status.HTTP_201_CREATED,
    tags=["measurements"],
    summary="Submit a computer performance measurement",
)
def create_measurement(payload: MeasurementCreate) -> Measurement:
    """Persist one measurement and return the stored row."""
    record = MeasurementRecord(
        id=uuid4(),
        hostname=payload.host_id,
        cpu_percent=payload.cpu_percent,
        memory_percent=payload.memory_percent,
        collected_at=payload.collected_at,
    )
    with SessionLocal() as session:
        session.add(record)
        session.commit()
        session.refresh(record)
        return to_response(record)


@app.get(
    "/measurements",
    response_model=list[Measurement],
    tags=["measurements"],
    summary="List persisted measurements",
)
def list_measurements() -> list[Measurement]:
    """Return all persisted measurements, oldest first."""
    with SessionLocal() as session:
        statement = select(MeasurementRecord).order_by(
            MeasurementRecord.collected_at, MeasurementRecord.id
        )
        records = session.scalars(statement).all()
        return [to_response(record) for record in records]
