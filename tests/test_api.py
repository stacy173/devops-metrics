from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app import main


class FakeSession:
    """Small in-memory stand-in for the SQLAlchemy session used by the routes."""

    def __init__(self, records: list[main.MeasurementRecord]):
        self.records = records

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, statement):
        return None

    def add(self, record):
        self.records.append(record)

    def commit(self):
        return None

    def refresh(self, record):
        return None

    def scalars(self, statement):
        ordered = sorted(
            self.records,
            key=lambda record: (record.collected_at, record.id),
        )
        return FakeScalarResult(ordered)


class FakeScalarResult:
    def __init__(self, records):
        self.records = records

    def all(self):
        return self.records


@pytest.fixture
def client(monkeypatch):
    records = []
    monkeypatch.setattr(main, "SessionLocal", lambda: FakeSession(records))
    return TestClient(main.app)


def test_health_reports_api_process(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_database_connection(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_ready_returns_503_when_database_is_unavailable(client, monkeypatch):
    def unavailable_session():
        raise OperationalError("connect", {}, Exception("database unavailable"))

    monkeypatch.setattr(main, "SessionLocal", unavailable_session)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}


def test_measurement_can_be_created_and_listed(client):
    payload = {
        "host_id": "test-host",
        "cpu_percent": 12.5,
        "memory_percent": 47.0,
        "collected_at": "2026-12-08T12:00:00Z",
    }

    created = client.post("/measurements", json=payload)
    listed = client.get("/measurements")

    assert created.status_code == 201
    created_record = created.json()
    assert created_record["host_id"] == "test-host"
    assert created_record["cpu_percent"] == 12.5
    assert created_record["memory_percent"] == 47.0
    assert created_record["id"]
    assert listed.status_code == 200
    assert listed.json() == [created_record]


@pytest.mark.parametrize(
    "payload",
    [
        {"host_id": "", "cpu_percent": 1, "memory_percent": 1},
        {"host_id": "host", "cpu_percent": -1, "memory_percent": 1},
        {"host_id": "host", "cpu_percent": 1, "memory_percent": 101},
        {
            "host_id": "host",
            "cpu_percent": 1,
            "memory_percent": 1,
            "collected_at": datetime(2026, 12, 8, 12, 0).isoformat(),
        },
    ],
)
def test_invalid_measurement_is_rejected(client, payload):
    response = client.post("/measurements", json=payload)

    assert response.status_code == 422
