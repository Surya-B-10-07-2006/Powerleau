"""Idempotent migration script from MongoDB Atlas to Google Cloud Firestore.

Usage:
    python -m backend.scripts.migrate_atlas_to_firestore [--dry-run]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv

from backend.database.firestore import (
    _CHUNK_CHAR_SIZE,
    _MAX_INLINE_RESULT_BYTES,
    _parse_timestamp,
    _resolve_credentials_path,
    _upload_result_to_gcs,
    db_manager,
)
from backend.utils.config import settings
from backend.utils.serialization import to_native

COLLECTIONS = ("users", "datasets", "analysis_runs", "exports", "audit_logs")
_TIMESTAMP_FIELDS = ("created_at", "updated_at", "completed_at", "timestamp")


def _count_firestore_collection(db: Any, col_name: str) -> int:
    return sum(1 for _ in db.collection(col_name).stream())


def _prepare_document(col_name: str, raw_doc: Dict[str, Any]) -> tuple[str, Dict[str, Any]]:
    doc = dict(raw_doc)
    mongo_id = doc.pop("_id", None)
    doc_id = str(doc.get("id") or mongo_id)
    doc["id"] = doc_id

    if col_name == "users":
        doc.pop("password_hash", None)
        if "email" in doc and isinstance(doc["email"], str):
            doc["email"] = doc["email"].lower().strip()
        doc.setdefault("role", "user")
        doc.setdefault("settings", {"theme": "system"})

    doc = to_native(doc)
    for field in _TIMESTAMP_FIELDS:
        if field in doc and doc[field] is not None:
            doc[field] = _parse_timestamp(doc[field])

    return doc_id, doc


def migrate(dry_run: bool = False) -> None:
    load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

    mongo_url = os.getenv("MONGODB_URL", "").strip()
    db_name = os.getenv("DATABASE_NAME", "powerleau").strip()
    if not mongo_url:
        raise RuntimeError("MONGODB_URL environment variable is required to run migration.")

    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise RuntimeError(
            "pymongo is required to run this one-off migration script. "
            "Install it temporarily with: pip install pymongo"
        ) from exc

    # Ensure Firestore credentials are valid
    _resolve_credentials_path(settings.FIREBASE_CREDENTIALS_PATH)
    import asyncio
    asyncio.run(db_manager.connect())
    fs_db = db_manager.require_db()

    mongo_client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)
    mongo_client.admin.command("ping")
    mongo_db = mongo_client[db_name]

    print(f"Source MongoDB database: {db_name}")
    print(f"Target Firestore project: {settings.FIREBASE_PROJECT_ID or 'from-service-account'}")
    print(f"Mode: {'DRY RUN (no writes)' if dry_run else 'LIVE MIGRATION'}\n")

    before_counts: Dict[str, Dict[str, int]] = {}
    for col in COLLECTIONS:
        before_counts[col] = {
            "mongo": mongo_db[col].count_documents({}),
            "firestore_before": _count_firestore_collection(fs_db, col),
        }

    print("Counts BEFORE migration:")
    for col, counts in before_counts.items():
        print(f"  {col:<15} mongo={counts['mongo']:<6} firestore={counts['firestore_before']}")

    migrated_counts: Dict[str, int] = {col: 0 for col in COLLECTIONS}

    for col in COLLECTIONS:
        cursor = mongo_db[col].find({})
        for raw_doc in cursor:
            doc_id, prepared = _prepare_document(col, raw_doc)
            migrated_counts[col] += 1

            if dry_run:
                continue

            doc_ref = fs_db.collection(col).document(doc_id)

            # Handle >1 MiB analysis_runs result payloads
            if col == "analysis_runs" and prepared.get("result") is not None:
                serialized = json.dumps(prepared["result"], allow_nan=False).encode("utf-8")
                if len(serialized) > _MAX_INLINE_RESULT_BYTES:
                    if (settings.FIREBASE_STORAGE_BUCKET or "").strip():
                        gcs_path = _upload_result_to_gcs(doc_id, serialized)
                        prepared["result"] = None
                        prepared["result_storage"] = "gcs"
                        prepared["result_storage_path"] = gcs_path
                        prepared["result_size_bytes"] = len(serialized)
                    else:
                        text = serialized.decode("utf-8")
                        chunks = [
                            text[i:i + _CHUNK_CHAR_SIZE]
                            for i in range(0, len(text), _CHUNK_CHAR_SIZE)
                        ]
                        chunks_col = doc_ref.collection("result_chunks")
                        for idx, chunk_str in enumerate(chunks):
                            chunks_col.document(f"{idx:04d}").set({
                                "index": idx,
                                "data": chunk_str,
                            })
                        prepared["result"] = None
                        prepared["result_storage"] = "subcollection"
                        prepared["result_chunk_count"] = len(chunks)
                        prepared["result_size_bytes"] = len(serialized)
                else:
                    prepared["result_storage"] = "inline"
                    prepared["result_size_bytes"] = len(serialized)

            doc_ref.set(prepared, merge=True)

    print("\nCounts AFTER migration:")
    for col in COLLECTIONS:
        fs_after = (
            before_counts[col]["firestore_before"]
            if dry_run
            else _count_firestore_collection(fs_db, col)
        )
        print(
            f"  {col:<15} processed={migrated_counts[col]:<6} firestore={fs_after}"
        )

    mongo_client.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Idempotently migrate PowerLeau data from MongoDB Atlas to Google Cloud Firestore."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Read and count documents without writing to Firestore.",
    )
    args = parser.parse_args()
    migrate(dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
