import os
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from backend.database.repositories import AnalysisRunRepository, AuditRepository, DatasetRepository
from backend.security.firebase_auth import get_current_user
from backend.utils.config import settings
from backend.routes.intelligence import delete_qa_history

router = APIRouter(prefix="/api/history", tags=["History"])

@router.get("")
async def get_history(user_payload: Dict[str, Any] = Depends(get_current_user)):
    runs = await AnalysisRunRepository.list_recent(user_id=user_payload["sub"], limit=50)
    return {"history": runs}

@router.get("/{run_id}")
async def get_history_item(
    run_id: str,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")
    return run

@router.delete("/{run_id}")
async def delete_run(
    run_id: str,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")

    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    deleted = await AnalysisRunRepository.delete(run_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Run not found.")

    # Clean up associated QA conversation history
    await delete_qa_history(run_id)

    await AuditRepository.log_event(
        "RUN_DELETED",
        {"run_id": run_id},
        user_payload["sub"]
    )
    return {"success": True, "message": "Run removed from history."}
