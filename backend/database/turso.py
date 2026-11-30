import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import libsql_client

from backend.utils.config import settings
from backend.utils.logger import logger
from backend.utils.serialization import to_native

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def _to_iso(value: Any = None) -> str:
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    if isinstance(value, str) and value.strip():
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()
    return datetime.now(timezone.utc).isoformat()


def _json_dumps(value: Any) -> str:
    return json.dumps(to_native(value), default=str)


def _json_loads(value: Any, default: Any = None) -> Any:
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return default
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            return default
    return default


def _rows_to_dicts(result_set: Any) -> List[Dict[str, Any]]:
    columns = list(result_set.columns)
    rows: List[Dict[str, Any]] = []
    for row in result_set.rows:
        rows.append({col: row[idx] for idx, col in enumerate(columns)})
    return rows


class TursoDBManager:
    client: Any = None
    is_connected: bool = False

    async def connect(self) -> None:
        if self.is_connected and self.client is not None:
            return

        url = (settings.TURSO_DATABASE_URL or "").strip().strip('"').strip("'")
        if not url:
            raise RuntimeError("FATAL: TURSO_DATABASE_URL is not configured. Set TURSO_DATABASE_URL in your .env file.")

        token = (settings.TURSO_AUTH_TOKEN or "").strip().strip('"').strip("'")
        if not url.startswith("file:") and not token:
            raise RuntimeError("FATAL: TURSO_AUTH_TOKEN is not configured. Set TURSO_AUTH_TOKEN in your .env file.")

        # Prefer HTTPS for remote Turso URLs
        if url.startswith("libsql://"):
            url = "https://" + url[len("libsql://"):]

        self._url = url
        self._token = token
        self.client = libsql_client.create_client_sync(url=url, auth_token=token or None)
        # Lightweight connectivity check
        await self.execute("SELECT 1")
        self.is_connected = True
        logger.info("Connected to Turso (libSQL) database")

    async def disconnect(self) -> None:
        if self.client is not None:
            try:
                await asyncio.to_thread(self.client.close)
            except Exception:
                pass
        self.is_connected = False
        self.client = None
        logger.info("Disconnected Turso (libSQL) client")

    def require_client(self) -> Any:
        if self.client is None:
            raise RuntimeError(
                "Turso client is not initialized. Ensure db_manager.connect() succeeded at startup."
            )
        return self.client

    async def execute(self, sql: str, params: Optional[List[Any]] = None) -> Any:
        client = self.require_client()
        try:
            return await asyncio.to_thread(client.execute, sql, params or [])
        except KeyError as exc:
            if str(exc).strip("'\"") == "result":
                body = await asyncio.to_thread(self._probe_error_body, sql, params or [])
                raise RuntimeError(f"Turso response missing 'result': {body}") from exc
            raise

    def _probe_error_body(self, sql: str, params: List[Any]) -> str:
        url = getattr(self, "_url", "") or (settings.TURSO_DATABASE_URL or "").strip().strip('"').strip("'")
        if url.startswith("libsql://"):
            url = "https://" + url[len("libsql://"):]
        token = getattr(self, "_token", "") or (settings.TURSO_AUTH_TOKEN or "").strip().strip('"').strip("'")
        if not url or url.startswith("file:"):
            return "No remote URL configured"
        import urllib.error
        import urllib.request
        req = urllib.request.Request(
            url,
            data=json.dumps({"statements": [{"q": sql, "params": params}]}).encode("utf-8"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as http_err:
            return f"HTTP {http_err.code}: {http_err.read().decode('utf-8', errors='replace')}"
        except Exception as probe_err:
            return f"Probe failed: {probe_err}"


db_manager = TursoDBManager()


def get_db() -> TursoDBManager:
    return db_manager


class UserRepository:
    @staticmethod
    def _deserialize(row: Dict[str, Any]) -> Dict[str, Any]:
        row["settings"] = _json_loads(row.get("settings"), {})
        return row

    @staticmethod
    async def get_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        res = await db_manager.execute("SELECT * FROM users WHERE id = ? LIMIT 1", [user_id])
        rows = _rows_to_dicts(res)
        return UserRepository._deserialize(rows[0]) if rows else None

    @staticmethod
    async def get_by_email(email: str) -> Optional[Dict[str, Any]]:
        res = await db_manager.execute("SELECT * FROM users WHERE email = ? LIMIT 1", [email.lower().strip()])
        rows = _rows_to_dicts(res)
        return UserRepository._deserialize(rows[0]) if rows else None

    @staticmethod
    async def create(
        user_id: str,
        email: str,
        name: str,
        password_hash: str,
        role: str = "user",
        provider: str = "password",
    ) -> Dict[str, Any]:
        normalized_email = email.lower().strip()
        now = _to_iso()
        try:
            await db_manager.execute(
                """
                INSERT INTO users (id, email, name, password_hash, role, provider, settings, created_at, updated_at, last_login_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [user_id, normalized_email, name, password_hash, role, provider, _json_dumps({}), now, now, now],
            )
        except Exception as exc:
            msg = str(exc).lower()
            if "unique" in msg or "constraint" in msg:
                raise ValueError("An account with this email already exists") from exc
            raise

        created = await UserRepository.get_by_id(user_id)
        if not created:
            raise RuntimeError("Failed to retrieve user after creation.")
        return created

    @staticmethod
    async def update_last_login(user_id: str) -> None:
        now = _to_iso()
        await db_manager.execute(
            "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
            [now, now, user_id],
        )

    @staticmethod
    async def update_settings(user_id: str, new_settings: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now = _to_iso()
        await db_manager.execute(
            "UPDATE users SET settings = ?, updated_at = ? WHERE id = ?",
            [_json_dumps(new_settings), now, user_id],
        )
        return await UserRepository.get_by_id(user_id)

    @staticmethod
    async def update(user_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generic update: accepts any subset of {name, picture, role, settings, updated_at}."""
        if not updates:
            return await UserRepository.get_by_id(user_id)
        allowed = {"name", "picture", "role", "settings"}
        set_clauses: List[str] = []
        params: List[Any] = []
        for k, v in updates.items():
            if k not in allowed:
                continue
            set_clauses.append(f"{k} = ?")
            if k == "settings":
                params.append(_json_dumps(v) if isinstance(v, (dict, list)) else v)
            else:
                params.append(v)
        if not set_clauses:
            return await UserRepository.get_by_id(user_id)
        set_clauses.append("updated_at = ?")
        params.append(_to_iso())
        params.append(user_id)
        sql = f"UPDATE users SET {', '.join(set_clauses)} WHERE id = ?"
        await db_manager.execute(sql, params)
        return await UserRepository.get_by_id(user_id)


class DatasetRepository:
    @staticmethod
    def _deserialize(row: Dict[str, Any]) -> Dict[str, Any]:
        row["columns"] = _json_loads(row.get("columns"), [])
        row["quality_score"] = _json_loads(row.get("quality_score"), {})
        row["cleaning_lineage"] = _json_loads(row.get("cleaning_lineage"), [])
        return row

    @staticmethod
    async def create(dataset_data: Dict[str, Any]) -> Dict[str, Any]:
        dataset_id = dataset_data.get("id") or str(uuid.uuid4())
        now = _to_iso(dataset_data.get("created_at"))
        await db_manager.execute(
            """
            INSERT INTO datasets (
                id, user_id, filename, file_format, file_size, sha256,
                raw_path, cleaned_path, raw_rows, raw_cols, cleaned_rows, cleaned_cols,
                columns, quality_score, cleaning_lineage, raw_blob, cleaned_blob, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                filename = excluded.filename,
                cleaned_rows = excluded.cleaned_rows,
                cleaned_cols = excluded.cleaned_cols,
                columns = excluded.columns,
                quality_score = excluded.quality_score,
                cleaning_lineage = excluded.cleaning_lineage,
                raw_blob = excluded.raw_blob,
                cleaned_blob = excluded.cleaned_blob
            """,
            [
                dataset_id,
                dataset_data["user_id"],
                dataset_data["filename"],
                dataset_data.get("file_format", ""),
                int(dataset_data.get("file_size", 0)),
                dataset_data.get("sha256", ""),
                dataset_data.get("raw_path", ""),
                dataset_data.get("cleaned_path", ""),
                int(dataset_data.get("raw_rows", 0)),
                int(dataset_data.get("raw_cols", 0)),
                int(dataset_data.get("cleaned_rows", 0)),
                int(dataset_data.get("cleaned_cols", 0)),
                _json_dumps(dataset_data.get("columns", [])),
                _json_dumps(dataset_data.get("quality_score", {})),
                _json_dumps(dataset_data.get("cleaning_lineage", [])),
                dataset_data.get("raw_blob"),
                dataset_data.get("cleaned_blob"),
                now,
            ],
        )
        return await DatasetRepository.get_by_id(dataset_id)  # type: ignore[return-value]

    @staticmethod
    async def get_by_id(dataset_id: str) -> Optional[Dict[str, Any]]:
        res = await db_manager.execute(
            """
            SELECT id, user_id, filename, file_format, file_size, sha256,
                   raw_path, cleaned_path, raw_rows, raw_cols, cleaned_rows, cleaned_cols,
                   columns, quality_score, cleaning_lineage, created_at
            FROM datasets WHERE id = ? LIMIT 1
            """,
            [dataset_id],
        )
        rows = _rows_to_dicts(res)
        return DatasetRepository._deserialize(rows[0]) if rows else None

    @staticmethod
    async def get_cleaned_blob(dataset_id: str) -> Optional[bytes]:
        res = await db_manager.execute(
            "SELECT cleaned_blob FROM datasets WHERE id = ? LIMIT 1",
            [dataset_id],
        )
        rows = _rows_to_dicts(res)
        if not rows:
            return None
        blob = rows[0].get("cleaned_blob")
        if blob is None:
            return None
        return bytes(blob) if not isinstance(blob, bytes) else blob

    @staticmethod
    async def list_by_user(user_id: str) -> List[Dict[str, Any]]:
        res = await db_manager.execute(
            """
            SELECT id, user_id, filename, file_format, file_size, sha256,
                   raw_path, cleaned_path, raw_rows, raw_cols, cleaned_rows, cleaned_cols,
                   columns, quality_score, cleaning_lineage, created_at
            FROM datasets WHERE user_id = ? ORDER BY created_at DESC
            """,
            [user_id],
        )
        return [DatasetRepository._deserialize(r) for r in _rows_to_dicts(res)]

    @staticmethod
    async def delete(dataset_id: str, user_id: str) -> bool:
        existing = await DatasetRepository.get_by_id(dataset_id)
        if not existing or existing.get("user_id") != user_id:
            return False
        await db_manager.execute("DELETE FROM datasets WHERE id = ? AND user_id = ?", [dataset_id, user_id])
        return True


class AnalysisRunRepository:
    @staticmethod
    def _deserialize(row: Dict[str, Any]) -> Dict[str, Any]:
        row["result"] = _json_loads(row.get("result"), None)
        return row

    @staticmethod
    async def create(run_data: Dict[str, Any]) -> Dict[str, Any]:
        run_id = run_data.get("id") or f"run_{uuid.uuid4().hex[:10]}"
        now = _to_iso(run_data.get("created_at"))
        result_val = run_data.get("result")
        result_json = _json_dumps(result_val) if result_val is not None else None
        await db_manager.execute(
            """
            INSERT INTO analysis_runs (
                id, dataset_id, dataset_name, user_id, status, stage,
                progress_pct, current_message, error_message, result, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status = excluded.status,
                stage = excluded.stage,
                progress_pct = excluded.progress_pct,
                current_message = excluded.current_message,
                error_message = excluded.error_message,
                result = excluded.result,
                updated_at = excluded.updated_at
            """,
            [
                run_id,
                run_data["dataset_id"],
                run_data.get("dataset_name", "Dataset"),
                run_data["user_id"],
                run_data.get("status", "queued"),
                run_data.get("stage", "queued"),
                int(run_data.get("progress_pct", 0)),
                run_data.get("current_message", ""),
                run_data.get("error_message"),
                result_json,
                now,
                now,
            ],
        )
        return await AnalysisRunRepository.get_by_id(run_id)  # type: ignore[return-value]

    @staticmethod
    async def get_by_id(run_id: str) -> Optional[Dict[str, Any]]:
        res = await db_manager.execute("SELECT * FROM analysis_runs WHERE id = ? LIMIT 1", [run_id])
        rows = _rows_to_dicts(res)
        return AnalysisRunRepository._deserialize(rows[0]) if rows else None

    @staticmethod
    async def update(run_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not updates:
            return await AnalysisRunRepository.get_by_id(run_id)
        allowed = {
            "status", "stage", "progress_pct", "current_message",
            "error_message", "result", "dataset_name",
        }
        set_clauses: List[str] = []
        params: List[Any] = []
        for k, v in updates.items():
            if k not in allowed:
                continue
            set_clauses.append(f"{k} = ?")
            if k == "result":
                params.append(_json_dumps(v) if v is not None else None)
            else:
                params.append(v)
        set_clauses.append("updated_at = ?")
        params.append(_to_iso())
        params.append(run_id)
        sql = f"UPDATE analysis_runs SET {', '.join(set_clauses)} WHERE id = ?"
        await db_manager.execute(sql, params)
        return await AnalysisRunRepository.get_by_id(run_id)

    @staticmethod
    async def list_by_user(user_id: str) -> List[Dict[str, Any]]:
        res = await db_manager.execute(
            "SELECT * FROM analysis_runs WHERE user_id = ? ORDER BY created_at DESC",
            [user_id],
        )
        return [AnalysisRunRepository._deserialize(r) for r in _rows_to_dicts(res)]

    @staticmethod
    async def list_recent(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Return up to `limit` runs for the user, newest first."""
        res = await db_manager.execute(
            "SELECT * FROM analysis_runs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            [user_id, limit],
        )
        return [AnalysisRunRepository._deserialize(r) for r in _rows_to_dicts(res)]

    @staticmethod
    async def delete(run_id: str, user_id: Optional[str] = None) -> bool:
        """Delete a run. If user_id is supplied, verify ownership first."""
        existing = await AnalysisRunRepository.get_by_id(run_id)
        if not existing:
            return False
        if user_id is not None and existing.get("user_id") != user_id:
            return False
        await db_manager.execute(
            "DELETE FROM analysis_runs WHERE id = ?",
            [run_id],
        )
        return True


class ExportRepository:
    @staticmethod
    async def create(export_data: Dict[str, Any]) -> Dict[str, Any]:
        export_id = export_data.get("id") or str(uuid.uuid4())
        now = _to_iso(export_data.get("created_at"))
        expires_at = export_data.get("expires_at") or (
            datetime.now(timezone.utc) + timedelta(days=7)
        ).isoformat()
        fmt = export_data.get("format") or export_data.get("export_type", "unknown")
        await db_manager.execute(
            """
            INSERT INTO exports (id, user_id, run_id, filename, format, size_bytes, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO NOTHING
            """,
            [
                export_id,
                export_data["user_id"],
                export_data["run_id"],
                export_data.get("filename", ""),
                fmt,
                int(export_data.get("size_bytes", 0)),
                now,
                _to_iso(expires_at),
            ],
        )
        return {
            "id": export_id,
            "user_id": export_data["user_id"],
            "run_id": export_data["run_id"],
            "filename": export_data.get("filename", ""),
            "format": fmt,
            "size_bytes": int(export_data.get("size_bytes", 0)),
            "created_at": now,
            "expires_at": _to_iso(expires_at),
        }

    @staticmethod
    async def list_by_run(run_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = await db_manager.execute(
            "SELECT * FROM exports WHERE run_id = ? AND user_id = ? ORDER BY created_at DESC",
            [run_id, user_id],
        )
        return _rows_to_dicts(res)

    @staticmethod
    async def list_by_user(user_id: str) -> List[Dict[str, Any]]:
        """Return all exports for a user, newest first."""
        res = await db_manager.execute(
            "SELECT * FROM exports WHERE user_id = ? ORDER BY created_at DESC",
            [user_id],
        )
        return _rows_to_dicts(res)


class AuditRepository:
    @staticmethod
    async def log_event(event_type: str, details: Dict[str, Any], user_id: str) -> None:
        log_id = str(uuid.uuid4())
        now = _to_iso()
        await db_manager.execute(
            """
            INSERT INTO audit_logs (id, user_id, event_type, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [log_id, user_id, event_type, _json_dumps(details), now],
        )

    @staticmethod
    async def list_by_user(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        res = await db_manager.execute(
            "SELECT * FROM audit_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            [user_id, limit],
        )
        rows = _rows_to_dicts(res)
        for r in rows:
            r["details"] = _json_loads(r.get("details"), {})
        return rows

    @staticmethod
    async def list_recent(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Alias for list_by_user kept for route compatibility."""
        return await AuditRepository.list_by_user(user_id, limit=limit)


class QAHistoryRepository:
    @staticmethod
    async def get_history(run_id: str, user_id: str) -> List[Dict[str, Any]]:
        run = await AnalysisRunRepository.get_by_id(run_id)
        if not run or run.get("user_id") != user_id:
            return []
        result = run.get("result") or {}
        if isinstance(result, dict):
            return result.get("qa_history", [])
        return []

    @staticmethod
    async def save_history(run_id: str, user_id: str, history: List[Dict[str, Any]]) -> None:
        run = await AnalysisRunRepository.get_by_id(run_id)
        if not run or run.get("user_id") != user_id:
            return
        result = run.get("result") or {}
        if isinstance(result, dict):
            result["qa_history"] = history
            await AnalysisRunRepository.update(run_id, {"result": result})

    @staticmethod
    async def delete_history(run_id: str, user_id: str) -> None:
        await QAHistoryRepository.save_history(run_id, user_id, [])
