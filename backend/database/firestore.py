import asyncio
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import firebase_admin
from firebase_admin import credentials, firestore, storage
from google.cloud.firestore_v1.base_query import FieldFilter

from backend.utils.config import settings
from backend.utils.logger import logger
from backend.utils.serialization import to_native

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent

# Stay safely under Firestore's 1 MiB (1,048,576 bytes) document limit
_MAX_INLINE_RESULT_BYTES = 750_000
_CHUNK_CHAR_SIZE = 700_000


def _resolve_credentials_path(raw_path: Optional[str]) -> Path:
    if not raw_path or not raw_path.strip():
        raise RuntimeError(
            "FATAL: FIREBASE_CREDENTIALS_PATH is not configured. "
            "Set FIREBASE_CREDENTIALS_PATH in your .env file to a valid Firebase service account JSON key."
        )
    p = Path(raw_path.strip())
    if not p.is_absolute():
        p = _ROOT_DIR / p
    if not p.is_file():
        raise RuntimeError(
            f"FATAL: Firebase credentials file not found at '{p}'. "
            "Verify FIREBASE_CREDENTIALS_PATH in your .env file."
        )
    return p


def _parse_timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str) and value.strip():
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def _normalize_timestamps_for_read(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _normalize_timestamps_for_read(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize_timestamps_for_read(v) for v in value]
    return value


def _clean_firestore_doc(snap: Any) -> Optional[Dict[str, Any]]:
    if not snap or not getattr(snap, "exists", False):
        return None
    data = snap.to_dict() or {}
    data.setdefault("id", snap.id)
    return _normalize_timestamps_for_read(to_native(data))


class FirestoreManager:
    app: Optional[firebase_admin.App] = None
    db: Any = None
    is_connected: bool = False

    async def connect(self) -> None:
        if self.is_connected and self.db is not None:
            return

        cred_path = _resolve_credentials_path(settings.FIREBASE_CREDENTIALS_PATH)
        try:
            cred = credentials.Certificate(str(cred_path))
            options: Dict[str, Any] = {}
            if settings.FIREBASE_PROJECT_ID and settings.FIREBASE_PROJECT_ID.strip():
                options["projectId"] = settings.FIREBASE_PROJECT_ID.strip()
            if settings.FIREBASE_STORAGE_BUCKET and settings.FIREBASE_STORAGE_BUCKET.strip():
                options["storageBucket"] = settings.FIREBASE_STORAGE_BUCKET.strip()

            if not firebase_admin._apps:
                self.app = firebase_admin.initialize_app(cred, options or None)
            else:
                self.app = firebase_admin.get_app()

            self.db = firestore.client(app=self.app)
            self.is_connected = True
            logger.info(
                f"Connected to Google Cloud Firestore (project: {settings.FIREBASE_PROJECT_ID or 'from-service-account'})"
            )
        except Exception as e:
            self.is_connected = False
            self.db = None
            raise RuntimeError(
                f"FATAL: Failed to initialize Firebase Admin / Firestore: {e}"
            ) from e

    async def disconnect(self) -> None:
        self.is_connected = False
        self.db = None
        logger.info("Disconnected Firestore client")

    def require_db(self) -> Any:
        if self.db is None:
            raise RuntimeError(
                "Firestore client is not initialized. Ensure db_manager.connect() succeeded at startup."
            )
        return self.db


db_manager = FirestoreManager()


def get_db() -> Any:
    return db_manager.db


def _upload_result_to_gcs(run_id: str, serialized_bytes: bytes) -> str:
    bucket_name = (settings.FIREBASE_STORAGE_BUCKET or "").strip()
    bucket = storage.bucket(bucket_name, app=db_manager.app)
    blob_path = f"analysis_results/{run_id}.json"
    blob = bucket.blob(blob_path)
    blob.upload_from_string(serialized_bytes, content_type="application/json")
    return blob_path


def _download_result_from_gcs(blob_path: str) -> Dict[str, Any]:
    bucket_name = (settings.FIREBASE_STORAGE_BUCKET or "").strip()
    bucket = storage.bucket(bucket_name, app=db_manager.app)
    blob = bucket.blob(blob_path)
    raw = blob.download_as_bytes()
    return json.loads(raw.decode("utf-8"))


def _delete_result_from_gcs(blob_path: str) -> None:
    try:
        bucket_name = (settings.FIREBASE_STORAGE_BUCKET or "").strip()
        bucket = storage.bucket(bucket_name, app=db_manager.app)
        blob = bucket.blob(blob_path)
        if blob.exists():
            blob.delete()
    except Exception as e:
        logger.warning(f"Could not delete GCS artifact {blob_path}: {e}")


class UserRepository:
    @staticmethod
    async def get_by_email(email: str) -> Optional[Dict[str, Any]]:
        email = email.lower().strip()
        db = db_manager.require_db()

        def _query():
            docs = list(
                db.collection("users")
                .where(filter=FieldFilter("email", "==", email))
                .limit(1)
                .stream()
            )
            return _clean_firestore_doc(docs[0]) if docs else None

        return await asyncio.to_thread(_query)

    @staticmethod
    async def get_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        db = db_manager.require_db()

        def _get():
            snap = db.collection("users").document(user_id).get()
            return _clean_firestore_doc(snap)

        return await asyncio.to_thread(_get)

    @staticmethod
    async def create(user_data: Dict[str, Any]) -> Dict[str, Any]:
        db = db_manager.require_db()
        uid = user_data.get("id") or str(uuid.uuid4())
        email = user_data["email"].lower().strip()
        now = datetime.now(timezone.utc)

        doc_payload = dict(user_data)
        doc_payload["id"] = uid
        doc_payload["email"] = email
        doc_payload["created_at"] = _parse_timestamp(doc_payload.get("created_at", now))
        doc_payload.setdefault("role", "user")
        doc_payload.setdefault("settings", {"theme": "system"})

        users_col = db.collection("users")
        doc_ref = users_col.document(uid)

        @firestore.transactional
        def _create_in_txn(transaction):
            existing = list(
                users_col.where(filter=FieldFilter("email", "==", email))
                .limit(1)
                .stream(transaction=transaction)
            )
            if existing and existing[0].id != uid:
                raise ValueError(f"A user with email '{email}' already exists.")
            transaction.set(doc_ref, doc_payload)

        def _run():
            transaction = db.transaction()
            _create_in_txn(transaction)
            return _normalize_timestamps_for_read(doc_payload)

        return await asyncio.to_thread(_run)

    @staticmethod
    async def get_or_create_from_firebase(decoded_token: Dict[str, Any]) -> Dict[str, Any]:
        """
        Look up user by Firebase UID. On first login:
        - If a migrated user doc exists with the same email, link it to this Firebase UID
          (migrating the user doc to users/{uid} and re-pointing user_id references).
        - Otherwise create a new users/{uid} document atomically in a transaction.
        """
        db = db_manager.require_db()
        uid = decoded_token["uid"]
        email = (decoded_token.get("email") or "").lower().strip()
        if not email:
            raise ValueError("Firebase token does not contain an email address.")

        name = decoded_token.get("name") or email.split("@")[0]
        avatar = decoded_token.get("picture")

        users_col = db.collection("users")
        target_ref = users_col.document(uid)

        def _sync_get_or_create() -> tuple[Dict[str, Any], Optional[str]]:
            snap = target_ref.get()
            if snap.exists:
                return _clean_firestore_doc(snap), None

            now = datetime.now(timezone.utc)
            migrated_from_id: Optional[str] = None
            result_doc: Dict[str, Any] = {}

            @firestore.transactional
            def _txn(transaction):
                nonlocal migrated_from_id, result_doc
                target_snap = target_ref.get(transaction=transaction)
                if target_snap.exists:
                    result_doc = _clean_firestore_doc(target_snap)
                    return

                existing_by_email = list(
                    users_col.where(filter=FieldFilter("email", "==", email))
                    .limit(1)
                    .stream(transaction=transaction)
                )

                if existing_by_email:
                    old_snap = existing_by_email[0]
                    old_data = old_snap.to_dict() or {}
                    migrated_from_id = old_snap.id
                    linked_data = {
                        **old_data,
                        "id": uid,
                        "email": email,
                        "name": old_data.get("name") or name,
                        "avatar": old_data.get("avatar") or avatar,
                        "role": old_data.get("role", "user"),
                        "settings": old_data.get("settings") or {"theme": "system"},
                        "created_at": _parse_timestamp(old_data.get("created_at", now)),
                        "updated_at": now,
                        "legacy_id": migrated_from_id,
                    }
                    linked_data.pop("password_hash", None)
                    transaction.set(target_ref, linked_data)
                    if migrated_from_id != uid:
                        transaction.delete(users_col.document(migrated_from_id))
                    result_doc = _normalize_timestamps_for_read(to_native(linked_data))
                else:
                    new_user = {
                        "id": uid,
                        "email": email,
                        "name": name,
                        "avatar": avatar,
                        "role": "user",
                        "settings": {"theme": "system"},
                        "created_at": now,
                    }
                    transaction.set(target_ref, new_user)
                    result_doc = _normalize_timestamps_for_read(new_user)

            transaction = db.transaction()
            _txn(transaction)
            return result_doc, migrated_from_id

        user_doc, old_uid = await asyncio.to_thread(_sync_get_or_create)

        if old_uid and old_uid != uid:
            await asyncio.to_thread(_reassign_user_ownership, db, old_uid, uid)
            logger.info(f"Linked migrated user '{email}' from legacy id '{old_uid}' to Firebase UID '{uid}'")

        return user_doc

    @staticmethod
    async def update(user_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        db = db_manager.require_db()
        payload = dict(update_data)
        payload["updated_at"] = datetime.now(timezone.utc)

        def _update():
            doc_ref = db.collection("users").document(user_id)
            snap = doc_ref.get()
            if not snap.exists:
                return None
            doc_ref.update(payload)
            return _clean_firestore_doc(doc_ref.get())

        return await asyncio.to_thread(_update)


def _reassign_user_ownership(db: Any, old_uid: str, new_uid: str) -> None:
    """Re-point migrated user_id fields on owned collections after first Google login."""
    for col_name in ("datasets", "analysis_runs", "exports", "audit_logs"):
        docs = list(
            db.collection(col_name)
            .where(filter=FieldFilter("user_id", "==", old_uid))
            .stream()
        )
        if not docs:
            continue
        batch = db.batch()
        count = 0
        for d in docs:
            batch.update(d.reference, {"user_id": new_uid})
            count += 1
            if count % 400 == 0:
                batch.commit()
                batch = db.batch()
        if count % 400 != 0:
            batch.commit()


class DatasetRepository:
    @staticmethod
    async def create(dataset_data: Dict[str, Any]) -> Dict[str, Any]:
        db = db_manager.require_db()
        doc = to_native(dict(dataset_data))
        doc_id = doc.get("id") or str(uuid.uuid4())
        doc["id"] = doc_id
        doc["created_at"] = _parse_timestamp(doc.get("created_at"))

        def _create():
            db.collection("datasets").document(doc_id).set(doc)
            return _normalize_timestamps_for_read(doc)

        return await asyncio.to_thread(_create)

    @staticmethod
    async def get_by_id(dataset_id: str) -> Optional[Dict[str, Any]]:
        db = db_manager.require_db()

        def _get():
            return _clean_firestore_doc(db.collection("datasets").document(dataset_id).get())

        return await asyncio.to_thread(_get)

    @staticmethod
    async def list_by_user(user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        db = db_manager.require_db()

        def _list():
            col = db.collection("datasets")
            query = col.where(filter=FieldFilter("user_id", "==", user_id)) if user_id else col
            docs = [_clean_firestore_doc(s) for s in query.stream()]
            docs = [d for d in docs if d is not None]
            docs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
            return docs[:limit]

        return await asyncio.to_thread(_list)

    @staticmethod
    async def delete(dataset_id: str) -> bool:
        db = db_manager.require_db()

        def _delete():
            ref = db.collection("datasets").document(dataset_id)
            if not ref.get().exists:
                return False
            ref.delete()
            return True

        return await asyncio.to_thread(_delete)


class AnalysisRunRepository:
    @staticmethod
    async def create(run_data: Dict[str, Any]) -> Dict[str, Any]:
        db = db_manager.require_db()
        doc = to_native(dict(run_data))
        run_id = doc.get("id") or str(uuid.uuid4())
        doc["id"] = run_id
        doc["created_at"] = _parse_timestamp(doc.get("created_at"))

        def _create():
            db.collection("analysis_runs").document(run_id).set(doc)
            return _normalize_timestamps_for_read(doc)

        return await asyncio.to_thread(_create)

    @staticmethod
    async def get_by_id(run_id: str) -> Optional[Dict[str, Any]]:
        db = db_manager.require_db()

        def _get():
            snap = db.collection("analysis_runs").document(run_id).get()
            doc = _clean_firestore_doc(snap)
            if not doc:
                return None

            storage_mode = doc.get("result_storage")
            if storage_mode == "gcs" and doc.get("result_storage_path"):
                doc["result"] = _download_result_from_gcs(doc["result_storage_path"])
            elif storage_mode == "subcollection":
                chunk_snaps = list(
                    db.collection("analysis_runs")
                    .document(run_id)
                    .collection("result_chunks")
                    .order_by("index")
                    .stream()
                )
                joined = "".join((c.to_dict() or {}).get("data", "") for c in chunk_snaps)
                if joined:
                    doc["result"] = json.loads(joined)
            return doc

        return await asyncio.to_thread(_get)

    @staticmethod
    async def update(run_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        db = db_manager.require_db()
        payload = to_native(dict(update_data))
        payload["updated_at"] = datetime.now(timezone.utc)
        if "completed_at" in payload and payload["completed_at"] is not None:
            payload["completed_at"] = _parse_timestamp(payload["completed_at"])

        def _update():
            doc_ref = db.collection("analysis_runs").document(run_id)
            if not doc_ref.get().exists:
                return None

            if "result" in payload and payload["result"] is not None:
                serialized = json.dumps(payload["result"], allow_nan=False).encode("utf-8")
                if len(serialized) > _MAX_INLINE_RESULT_BYTES:
                    if (settings.FIREBASE_STORAGE_BUCKET or "").strip():
                        gcs_path = _upload_result_to_gcs(run_id, serialized)
                        payload["result"] = None
                        payload["result_storage"] = "gcs"
                        payload["result_storage_path"] = gcs_path
                        payload["result_size_bytes"] = len(serialized)
                    else:
                        text = serialized.decode("utf-8")
                        chunks = [
                            text[i:i + _CHUNK_CHAR_SIZE]
                            for i in range(0, len(text), _CHUNK_CHAR_SIZE)
                        ]
                        chunks_col = doc_ref.collection("result_chunks")
                        for old_chunk in chunks_col.stream():
                            old_chunk.reference.delete()
                        for idx, chunk_str in enumerate(chunks):
                            chunks_col.document(f"{idx:04d}").set({
                                "index": idx,
                                "data": chunk_str,
                            })
                        payload["result"] = None
                        payload["result_storage"] = "subcollection"
                        payload["result_chunk_count"] = len(chunks)
                        payload["result_size_bytes"] = len(serialized)
                else:
                    payload["result_storage"] = "inline"
                    payload["result_size_bytes"] = len(serialized)

            doc_ref.update(payload)
            return _clean_firestore_doc(doc_ref.get())

        return await asyncio.to_thread(_update)

    @staticmethod
    async def list_recent(user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        db = db_manager.require_db()

        def _list():
            col = db.collection("analysis_runs")
            query = col.where(filter=FieldFilter("user_id", "==", user_id)) if user_id else col
            docs = [_clean_firestore_doc(s) for s in query.stream()]
            docs = [d for d in docs if d is not None]
            docs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
            return docs[:limit]

        return await asyncio.to_thread(_list)

    @staticmethod
    async def delete(run_id: str) -> bool:
        db = db_manager.require_db()

        def _delete():
            doc_ref = db.collection("analysis_runs").document(run_id)
            snap = doc_ref.get()
            if not snap.exists:
                return False
            data = snap.to_dict() or {}
            if data.get("result_storage") == "gcs" and data.get("result_storage_path"):
                _delete_result_from_gcs(data["result_storage_path"])
            for chunk in doc_ref.collection("result_chunks").stream():
                chunk.reference.delete()
            doc_ref.delete()
            return True

        return await asyncio.to_thread(_delete)


class ExportRepository:
    @staticmethod
    async def create(export_data: Dict[str, Any]) -> Dict[str, Any]:
        db = db_manager.require_db()
        doc = to_native(dict(export_data))
        export_id = doc.get("id") or str(uuid.uuid4())
        doc["id"] = export_id
        doc["created_at"] = _parse_timestamp(doc.get("created_at"))

        def _create():
            db.collection("exports").document(export_id).set(doc)
            return _normalize_timestamps_for_read(doc)

        return await asyncio.to_thread(_create)

    @staticmethod
    async def list_by_user(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        db = db_manager.require_db()

        def _list():
            docs = [
                _clean_firestore_doc(s)
                for s in db.collection("exports")
                .where(filter=FieldFilter("user_id", "==", user_id))
                .stream()
            ]
            docs = [d for d in docs if d is not None]
            docs.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
            return docs[:limit]

        return await asyncio.to_thread(_list)


class AuditRepository:
    @staticmethod
    async def log_event(event_type: str, details: Dict[str, Any], user_id: Optional[str] = None) -> None:
        db = db_manager.require_db()
        log_id = str(uuid.uuid4())
        log_entry = {
            "id": log_id,
            "timestamp": datetime.now(timezone.utc),
            "event_type": event_type,
            "user_id": user_id,
            "details": to_native(details),
        }

        def _insert():
            db.collection("audit_logs").document(log_id).set(log_entry)

        await asyncio.to_thread(_insert)
        logger.info(f"[AUDIT] {event_type} - {details.get('action', '')}")

    @staticmethod
    async def list_recent(user_id: Optional[str] = None, limit: int = 15) -> List[Dict[str, Any]]:
        db = db_manager.require_db()

        def _list():
            col = db.collection("audit_logs")
            query = col.where(filter=FieldFilter("user_id", "==", user_id)) if user_id else col
            docs = [_clean_firestore_doc(s) for s in query.stream()]
            docs = [d for d in docs if d is not None]
            docs.sort(key=lambda x: str(x.get("timestamp", "")), reverse=True)
            return docs[:limit]

        return await asyncio.to_thread(_list)


class QAHistoryRepository:
    @staticmethod
    async def get(run_id: str) -> List[Dict[str, str]]:
        db = db_manager.require_db()

        def _get():
            snap = db.collection("qa_history").document(run_id).get()
            if not snap.exists:
                return []
            data = snap.to_dict() or {}
            return list(data.get("history", []))

        return await asyncio.to_thread(_get)

    @staticmethod
    async def save(run_id: str, history: List[Dict[str, str]]) -> None:
        db = db_manager.require_db()

        def _save():
            db.collection("qa_history").document(run_id).set({
                "run_id": run_id,
                "history": history,
                "updated_at": datetime.now(timezone.utc),
            })

        await asyncio.to_thread(_save)

    @staticmethod
    async def delete(run_id: str) -> None:
        db = db_manager.require_db()

        def _delete():
            db.collection("qa_history").document(run_id).delete()

        await asyncio.to_thread(_delete)
