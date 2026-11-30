import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.database.turso import (
    AnalysisRunRepository,
    DatasetRepository,
    ExportRepository,
    UserRepository,
    db_manager,
)
from backend.main import app
from backend.security.firebase_auth import get_current_user


class _FakeResultSet:
    def __init__(self, columns, rows):
        self.columns = columns
        self.rows = rows


class _LocalSQLiteClient:
    def __init__(self, db_path: Path):
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                name TEXT,
                picture TEXT,
                role TEXT,
                settings TEXT,
                created_at TEXT,
                updated_at TEXT,
                last_login_at TEXT
            );
            CREATE TABLE IF NOT EXISTS datasets (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_format TEXT,
                file_size INTEGER,
                sha256 TEXT,
                raw_path TEXT,
                cleaned_path TEXT,
                raw_rows INTEGER,
                raw_cols INTEGER,
                cleaned_rows INTEGER,
                cleaned_cols INTEGER,
                columns TEXT,
                quality_score TEXT,
                cleaning_lineage TEXT,
                raw_blob BLOB,
                cleaned_blob BLOB,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS analysis_runs (
                id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                dataset_name TEXT,
                user_id TEXT NOT NULL,
                status TEXT,
                stage TEXT,
                progress_pct INTEGER,
                current_message TEXT,
                error_message TEXT,
                result TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS exports (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                filename TEXT,
                format TEXT,
                size_bytes INTEGER,
                created_at TEXT,
                expires_at TEXT
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                event_type TEXT,
                details TEXT,
                created_at TEXT
            );
            """
        )
        self.conn.commit()

    def execute(self, sql: str, params=None):
        cur = self.conn.cursor()
        cur.execute(sql, params or [])
        self.conn.commit()
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchall() if cur.description else []
        return _FakeResultSet(cols, rows)

    def close(self):
        self.conn.close()


@pytest.fixture
def local_turso(tmp_path):
    client = _LocalSQLiteClient(tmp_path / "test_turso.db")
    db_manager.client = client
    db_manager.is_connected = True
    yield client
    client.close()
    db_manager.client = None
    db_manager.is_connected = False


@pytest.mark.asyncio
async def test_duplicate_email_handling(local_turso):
    await UserRepository.get_or_create_from_firebase({"uid": "u1", "email": "dup@example.com", "name": "One"})
    with pytest.raises(ValueError, match="already exists"):
        await UserRepository.get_or_create_from_firebase({"uid": "u2", "email": "dup@example.com", "name": "Two"})


@pytest.mark.asyncio
async def test_json_and_datetime_roundtrip(local_turso):
    ds = await DatasetRepository.create(
        {
            "id": "ds1",
            "user_id": "u1",
            "filename": "sales.csv",
            "columns": [{"name": "revenue", "dtype": "float64"}],
            "quality_score": {"overall_score": 98.5, "grade": "A"},
            "cleaning_lineage": ["dropped_nulls"],
            "raw_blob": b"a,b\n1,2\n",
            "cleaned_blob": b"PAR1",
            "created_at": datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
        }
    )
    assert ds["columns"] == [{"name": "revenue", "dtype": "float64"}]
    assert ds["quality_score"]["grade"] == "A"
    assert ds["created_at"].startswith("2026-01-01T12:00:00")
    assert await DatasetRepository.get_cleaned_blob("ds1") == b"PAR1"


def test_upload_size_limit_returns_413(local_turso, monkeypatch):
    from backend.utils.config import settings

    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 1)
    app.dependency_overrides[get_current_user] = lambda: {"sub": "u1", "email": "u1@example.com"}
    try:
        client = TestClient(app)
        big_csv = b"a,b\n" + (b"1,2\n" * 400_000)  # > 1 MB
        resp = client.post(
            "/api/datasets/upload",
            files={"file": ("big.csv", big_csv, "text/csv")},
        )
        assert resp.status_code == 413
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_export_without_storage_path(local_turso):
    await AnalysisRunRepository.create(
        {
            "id": "run1",
            "dataset_id": "ds1",
            "dataset_name": "sales.csv",
            "user_id": "u1",
            "status": "completed",
            "result": {"narrative": "Test narrative"},
        }
    )
    meta = await ExportRepository.create(
        {
            "user_id": "u1",
            "run_id": "run1",
            "filename": "report.pdf",
            "format": "pdf",
            "size_bytes": 1234,
        }
    )
    assert meta["format"] == "pdf"
    assert "expires_at" in meta
    rows = await ExportRepository.list_by_run("run1", "u1")
    assert len(rows) == 1
    assert rows[0]["filename"] == "report.pdf"
