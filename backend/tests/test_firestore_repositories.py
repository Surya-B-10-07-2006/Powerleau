from datetime import datetime, timezone
from typing import Any, Dict, List
import pytest

import backend.database.firestore as fs_mod
from backend.database.firestore import (
    AnalysisRunRepository,
    AuditRepository,
    DatasetRepository,
    UserRepository,
)


class _FakeSnapshot:
    def __init__(self, doc_id: str, data: Dict[str, Any] | None, ref: Any = None):
        self.id = doc_id
        self._data = data
        self.exists = data is not None
        self.reference = ref

    def to_dict(self) -> Dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class _FakeQuery:
    def __init__(self, col: "_FakeCollection", filters: List[tuple] | None = None, order_field: str | None = None):
        self._col = col
        self._filters = filters or []
        self._order_field = order_field
        self._limit: int | None = None

    def where(self, filter: Any = None, **kwargs):
        field = filter.field_path
        val = filter.value
        return _FakeQuery(self._col, [*self._filters, (field, val)], self._order_field)

    def order_by(self, field: str):
        return _FakeQuery(self._col, self._filters, field)

    def limit(self, n: int):
        q = _FakeQuery(self._col, self._filters, self._order_field)
        q._limit = n
        return q

    def stream(self, transaction: Any = None):
        items = []
        for doc_id, data in self._col._docs.items():
            if all(data.get(f) == v for f, v in self._filters):
                items.append(_FakeSnapshot(doc_id, data, self._col.document(doc_id)))
        if self._order_field:
            items.sort(key=lambda s: (s.to_dict() or {}).get(self._order_field, 0))
        if self._limit is not None:
            items = items[: self._limit]
        return iter(items)


class _FakeDocRef:
    def __init__(self, col: "_FakeCollection", doc_id: str):
        self._col = col
        self.id = doc_id
        self._subcollections: Dict[str, _FakeCollection] = {}

    def get(self, transaction: Any = None):
        return _FakeSnapshot(self.id, self._col._docs.get(self.id), self)

    def set(self, data: Dict[str, Any], merge: bool = False):
        if merge and self.id in self._col._docs:
            self._col._docs[self.id].update(data)
        else:
            self._col._docs[self.id] = dict(data)

    def update(self, data: Dict[str, Any]):
        if self.id not in self._col._docs:
            raise KeyError(self.id)
        self._col._docs[self.id].update(data)

    def delete(self):
        self._col._docs.pop(self.id, None)

    def collection(self, name: str) -> "_FakeCollection":
        if name not in self._subcollections:
            self._subcollections[name] = _FakeCollection()
        return self._subcollections[name]


class _FakeCollection:
    def __init__(self):
        self._docs: Dict[str, Dict[str, Any]] = {}
        self._doc_refs: Dict[str, _FakeDocRef] = {}

    def document(self, doc_id: str) -> _FakeDocRef:
        if doc_id not in self._doc_refs:
            self._doc_refs[doc_id] = _FakeDocRef(self, doc_id)
        return self._doc_refs[doc_id]

    def where(self, filter: Any = None):
        return _FakeQuery(self).where(filter=filter)

    def order_by(self, field: str):
        return _FakeQuery(self).order_by(field)

    def stream(self):
        return _FakeQuery(self).stream()


class _FakeTransaction:
    _read_only = False
    _max_attempts = 1
    _id = b"fake-txn"

    def _begin(self, *args, **kwargs):
        pass

    def _clean_up(self):
        pass

    def _commit(self):
        return []

    def _rollback(self):
        pass

    def set(self, ref: _FakeDocRef, data: Dict[str, Any]):
        ref.set(data)

    def delete(self, ref: _FakeDocRef):
        ref.delete()


class _FakeBatch:
    def __init__(self):
        self._ops = []

    def update(self, ref: _FakeDocRef, data: Dict[str, Any]):
        self._ops.append((ref, data))

    def commit(self):
        for ref, data in self._ops:
            ref.update(data)
        self._ops.clear()


class _FakeFirestoreDB:
    def __init__(self):
        self._cols: Dict[str, _FakeCollection] = {}

    def collection(self, name: str) -> _FakeCollection:
        if name not in self._cols:
            self._cols[name] = _FakeCollection()
        return self._cols[name]

    def transaction(self) -> _FakeTransaction:
        return _FakeTransaction()

    def batch(self) -> _FakeBatch:
        return _FakeBatch()


@pytest.fixture
def fake_firestore(monkeypatch):
    fake_db = _FakeFirestoreDB()
    monkeypatch.setattr(fs_mod.db_manager, "db", fake_db)
    monkeypatch.setattr(fs_mod.db_manager, "is_connected", True)
    monkeypatch.setattr(fs_mod.settings, "FIREBASE_STORAGE_BUCKET", None)
    return fake_db


@pytest.mark.asyncio
async def test_user_unique_email_and_migrated_linking(fake_firestore):
    # Seed a migrated user with legacy UUID id
    legacy_id = "legacy-uuid-001"
    fake_firestore.collection("users").document(legacy_id).set({
        "id": legacy_id,
        "email": "migrated@example.com",
        "name": "Migrated User",
        "role": "admin",
        "settings": {"theme": "dark"},
        "created_at": datetime(2025, 1, 1, tzinfo=timezone.utc),
    })
    fake_firestore.collection("datasets").document("ds-1").set({
        "id": "ds-1",
        "user_id": legacy_id,
        "filename": "sales.csv",
        "created_at": datetime(2025, 1, 2, tzinfo=timezone.utc),
    })

    # First Google sign-in links legacy user to Firebase UID
    linked = await UserRepository.get_or_create_from_firebase({
        "uid": "firebase-uid-999",
        "email": "migrated@example.com",
        "name": "Migrated User",
        "picture": "https://example.com/pic.png",
    })
    assert linked["id"] == "firebase-uid-999"
    assert linked["role"] == "admin"
    assert linked["settings"] == {"theme": "dark"}
    assert fake_firestore.collection("users").document(legacy_id).get().exists is False

    # Dataset ownership reassigned to new Firebase UID
    ds = await DatasetRepository.get_by_id("ds-1")
    assert ds is not None
    assert ds["user_id"] == "firebase-uid-999"

    # Attempting to create another user with the same email fails in transaction
    with pytest.raises(ValueError, match="already exists"):
        await UserRepository.create({
            "id": "another-uid",
            "email": "migrated@example.com",
            "name": "Duplicate",
        })


@pytest.mark.asyncio
async def test_large_analysis_result_chunks_under_1mib(fake_firestore):
    await AnalysisRunRepository.create({
        "id": "run_big",
        "dataset_id": "ds-1",
        "user_id": "uid-1",
        "status": "running",
    })

    # >750 KB payload triggers subcollection chunking when GCS bucket is unset
    big_payload = {"big_blob": "x" * 900_000}
    await AnalysisRunRepository.update("run_big", {
        "status": "completed",
        "result": big_payload,
    })

    raw_doc = fake_firestore.collection("analysis_runs").document("run_big").get().to_dict()
    assert raw_doc["result"] is None
    assert raw_doc["result_storage"] == "subcollection"
    assert raw_doc["result_chunk_count"] >= 2

    loaded = await AnalysisRunRepository.get_by_id("run_big")
    assert loaded is not None
    assert loaded["result"] == big_payload


@pytest.mark.asyncio
async def test_audit_log_uses_datetime_timestamp(fake_firestore):
    await AuditRepository.log_event("TEST_EVENT", {"action": "verify"}, "uid-1")
    logs = await AuditRepository.list_recent("uid-1")
    assert len(logs) == 1
    assert logs[0]["event_type"] == "TEST_EVENT"
    assert isinstance(logs[0]["timestamp"], str)
