import os
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from backend.database.repositories import UserRepository, DatasetRepository, AnalysisRunRepository, AuditRepository
from backend.security.firebase_auth import get_current_user
from backend.schemas.user import UserUpdate
from backend.utils.config import settings

router = APIRouter(prefix="/api/profile", tags=["Profile"])

@router.get("/activity")
async def get_user_activity(user_payload: Dict[str, Any] = Depends(get_current_user)):
    user_id = user_payload["sub"]

    datasets = await DatasetRepository.list_by_user(user_id)
    runs = await AnalysisRunRepository.list_recent(user_id)
    audit_logs = await AuditRepository.list_recent(user_id, limit=15)

    # amazonq-ignore-next-line
    user_exports_dir = os.path.join(settings.EXPORTS_DIR, user_id)
    exports_count = len(os.listdir(user_exports_dir)) if os.path.exists(user_exports_dir) else 0

    return {
        "stats": {
            "datasets_uploaded": len(datasets),
            "analyses_completed": sum(1 for r in runs if r.get("status") == "completed"),
            "exports_generated": exports_count
        },
        "recent_datasets": datasets[:5],
        "recent_runs": runs[:5],
        "audit_logs": audit_logs
    }

@router.put("/settings")
async def update_settings(update_data: UserUpdate, user_payload: Dict[str, Any] = Depends(get_current_user)):
    user_id = user_payload["sub"]
    up_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    updated = await UserRepository.update(user_id, up_dict)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return {"success": True, "user": updated}
