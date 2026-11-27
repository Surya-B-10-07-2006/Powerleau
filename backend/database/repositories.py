from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import uuid
from backend.database.connection import db_manager
from backend.utils.logger import logger
from backend.utils.serialization import to_native

def _clean_mongo_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not doc:
        return None
    # Copy before mutating so the original Motor document is never modified
    doc = dict(doc)
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return to_native(doc)


class RevokedTokenRepository:
    @staticmethod
    async def add(jti: str) -> None:
        if db_manager.is_connected and db_manager.db is not None:
            try:
                await db_manager.db.revoked_tokens.update_one(
                    {"jti": jti},
                    {"$setOnInsert": {"jti": jti, "revoked_at": datetime.now(timezone.utc)}},
                    upsert=True
                )
                return
            except Exception as e:
                logger.warning(f"RevokedTokenRepository.add MongoDB error: {e}")
        with db_manager._lock:
            db_manager._memory_store["revoked_tokens"][jti] = True

    @staticmethod
    async def is_revoked(jti: str) -> bool:
        if db_manager.is_connected and db_manager.db is not None:
            try:
                doc = await db_manager.db.revoked_tokens.find_one({"jti": jti}, {"_id": 1})
                return doc is not None
            except Exception as e:
                logger.warning(f"RevokedTokenRepository.is_revoked MongoDB error: {e}")
        with db_manager._lock:
            return jti in db_manager._memory_store["revoked_tokens"]


class UserRepository:
    @staticmethod
    async def get_by_email(email: str) -> Optional[Dict[str, Any]]:
        email = email.lower().strip()
        if db_manager.is_connected and db_manager.db is not None:
            doc = await db_manager.db.users.find_one({"email": email})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            return db_manager._memory_store["users"].get(email)

    @staticmethod
    async def get_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            doc = await db_manager.db.users.find_one({"id": user_id})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            users_snapshot = list(db_manager._memory_store["users"].values())
        for u in users_snapshot:
            if u.get("id") == user_id:
                return u
        return None

    @staticmethod
    async def create(user_data: Dict[str, Any]) -> Dict[str, Any]:
        user_data["created_at"] = datetime.now(timezone.utc).isoformat()
        if "id" not in user_data:
            user_data["id"] = str(uuid.uuid4())
        email = user_data["email"].lower().strip()
        user_data["email"] = email

        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.users.insert_one(user_data.copy())
        else:
            with db_manager._lock:
                db_manager._memory_store["users"][email] = user_data
        return user_data

    @staticmethod
    async def update(user_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.users.update_one({"id": user_id}, {"$set": update_data})
            doc = await db_manager.db.users.find_one({"id": user_id})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            for email, u in db_manager._memory_store["users"].items():
                if u.get("id") == user_id:
                    u.update(update_data)
                    return u
        return None

class DatasetRepository:
    @staticmethod
    async def create(dataset_data: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in dataset_data:
            dataset_data["id"] = str(uuid.uuid4())
        if "created_at" not in dataset_data:
            dataset_data["created_at"] = datetime.now(timezone.utc).isoformat()

        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.datasets.insert_one(dataset_data.copy())
        else:
            with db_manager._lock:
                db_manager._memory_store["datasets"][dataset_data["id"]] = dataset_data
        return dataset_data

    @staticmethod
    async def get_by_id(dataset_id: str) -> Optional[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            doc = await db_manager.db.datasets.find_one({"id": dataset_id})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            return db_manager._memory_store["datasets"].get(dataset_id)

    @staticmethod
    async def list_by_user(user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            query = {"user_id": user_id} if user_id else {}
            cursor = db_manager.db.datasets.find(query).sort("created_at", -1).limit(limit)
            items = []
            async for doc in cursor:
                items.append(_clean_mongo_doc(doc))
            return items
        with db_manager._lock:
            items = list(db_manager._memory_store["datasets"].values())
        if user_id:
            items = [d for d in items if d.get("user_id") == user_id]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[:limit]

    @staticmethod
    async def delete(dataset_id: str) -> bool:
        if db_manager.is_connected and db_manager.db is not None:
            res = await db_manager.db.datasets.delete_one({"id": dataset_id})
            return res.deleted_count > 0
        with db_manager._lock:
            if dataset_id in db_manager._memory_store["datasets"]:
                del db_manager._memory_store["datasets"][dataset_id]
                return True
        return False

class AnalysisRunRepository:
    @staticmethod
    async def create(run_data: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in run_data:
            run_data["id"] = str(uuid.uuid4())
        if "created_at" not in run_data:
            run_data["created_at"] = datetime.now(timezone.utc).isoformat()
        run_data = to_native(run_data)

        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.analysis_runs.insert_one(run_data.copy())
        else:
            with db_manager._lock:
                db_manager._memory_store["analysis_runs"][run_data["id"]] = run_data
        return run_data

    @staticmethod
    async def get_by_id(run_id: str) -> Optional[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            doc = await db_manager.db.analysis_runs.find_one({"id": run_id})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            return to_native(db_manager._memory_store["analysis_runs"].get(run_id))

    @staticmethod
    async def update(run_id: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        update_data = to_native(update_data)
        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.analysis_runs.update_one({"id": run_id}, {"$set": update_data})
            doc = await db_manager.db.analysis_runs.find_one({"id": run_id})
            return _clean_mongo_doc(doc)
        with db_manager._lock:
            if run_id in db_manager._memory_store["analysis_runs"]:
                db_manager._memory_store["analysis_runs"][run_id].update(update_data)
                return to_native(db_manager._memory_store["analysis_runs"][run_id])
        return None

    @staticmethod
    async def list_recent(user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            query = {"user_id": user_id} if user_id else {}
            cursor = db_manager.db.analysis_runs.find(query).sort("created_at", -1).limit(limit)
            items = []
            async for doc in cursor:
                items.append(_clean_mongo_doc(doc))
            return items
        with db_manager._lock:
            items = list(db_manager._memory_store["analysis_runs"].values())
        if user_id:
            items = [r for r in items if r.get("user_id") == user_id]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return to_native(items[:limit])

    @staticmethod
    async def delete(run_id: str) -> bool:
        if db_manager.is_connected and db_manager.db is not None:
            res = await db_manager.db.analysis_runs.delete_one({"id": run_id})
            return res.deleted_count > 0
        with db_manager._lock:
            if run_id in db_manager._memory_store["analysis_runs"]:
                del db_manager._memory_store["analysis_runs"][run_id]
                return True
        return False

class AuditRepository:
    @staticmethod
    async def log_event(event_type: str, details: Dict[str, Any], user_id: Optional[str] = None):
        log_entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "details": details
        }
        if db_manager.is_connected and db_manager.db is not None:
            await db_manager.db.audit_logs.insert_one(log_entry.copy())
        else:
            with db_manager._lock:
                db_manager._memory_store["audit_logs"].append(log_entry)
        logger.info(f"[AUDIT] {event_type} - {details.get('action', '')}")

    @staticmethod
    async def list_recent(user_id: Optional[str] = None, limit: int = 15) -> List[Dict[str, Any]]:
        if db_manager.is_connected and db_manager.db is not None:
            query = {"user_id": user_id} if user_id else {}
            cursor = db_manager.db.audit_logs.find(query).sort("timestamp", -1).limit(limit)
            items = []
            async for doc in cursor:
                items.append(_clean_mongo_doc(doc))
            return items
        with db_manager._lock:
            logs = list(db_manager._memory_store["audit_logs"])
        if user_id:
            logs = [l for l in logs if l.get("user_id") == user_id]
        logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return logs[:limit]
