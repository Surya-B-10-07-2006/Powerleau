from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional, Dict, Any, List, Union
import threading
from backend.utils.config import settings
from backend.utils.logger import logger


class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    is_connected: bool = False

    def __init__(self):
        self._lock = threading.Lock()
        self._memory_store: Dict[str, Union[Dict[str, Any], List[Any]]] = {
            "users": {},
            "datasets": {},
            "analysis_runs": {},
            "exports": {},
            "audit_logs": [],
            "revoked_tokens": {},
        }

    async def connect(self):
        try:
            self.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
            )
            await self.client.admin.command("ping")

            # Auto-detect existing database case to prevent MongoDB Windows case-collision
            db_names = await self.client.list_database_names()
            target_db_name = next(
                (d for d in db_names if d.lower() == settings.DATABASE_NAME.lower()),
                settings.DATABASE_NAME,
            )
            self.db = self.client[target_db_name]
            self.is_connected = True
            logger.info(
                f"Connected to MongoDB at {settings.MONGODB_URL} (database: {target_db_name})"
            )
            await self._create_indexes()

        except Exception as e:
            self.is_connected = False
            if not settings.ALLOW_IN_MEMORY_DB:
                # A missing database is a hard failure by default — do not silently
                # fall back to in-memory storage where data would be lost on restart.
                raise RuntimeError(
                    f"FATAL: Cannot connect to MongoDB at {settings.MONGODB_URL}. "
                    "Fix the connection or set ALLOW_IN_MEMORY_DB=true to allow "
                    f"the in-memory fallback (development/testing only). Original error: {e}"
                ) from e

            logger.warning(
                f"Could not connect to MongoDB ({e}). "
                "Falling back to in-memory persistence (ALLOW_IN_MEMORY_DB=true)."
            )

    async def _create_indexes(self):
        if not self.is_connected or self.db is None:
            return
        try:
            await self.db.users.create_index("email", unique=True)
            await self.db.datasets.create_index("created_at")
            await self.db.analysis_runs.create_index("dataset_id")
            await self.db.analysis_runs.create_index("created_at")
            await self.db.revoked_tokens.create_index("jti", unique=True)
            await self.db.revoked_tokens.create_index(
                "expires_at", expireAfterSeconds=0
            )
        except Exception as e:
            logger.warning(f"Index creation warning: {e}")

    async def disconnect(self):
        if self.client:
            self.client.close()
            self.is_connected = False
            logger.info("Disconnected from MongoDB")


db_manager = DatabaseManager()


def get_db() -> Optional[AsyncIOMotorDatabase]:
    return db_manager.db
