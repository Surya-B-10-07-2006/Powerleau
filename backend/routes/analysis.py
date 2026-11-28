import os
import asyncio
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, status
from typing import Dict, Any
from backend.database.repositories import DatasetRepository, AnalysisRunRepository, AuditRepository
from backend.security.firebase_auth import get_current_user
from backend.execution.pipeline import ExecutionPipeline
from backend.utils.logger import logger

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


async def _build_and_queue_analysis(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    user_payload: Dict[str, Any]
) -> Dict[str, Any]:
    dataset = await DatasetRepository.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    if dataset.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    cleaned_path = dataset.get("cleaned_path")
    if not cleaned_path or not os.path.exists(cleaned_path):
        raise HTTPException(status_code=400, detail="Cleaned dataset representation missing.")

    run_id = f"run_{uuid.uuid4().hex[:10]}"
    user_id = user_payload["sub"]

    run_record = {
        "id": run_id,
        "dataset_id": dataset_id,
        "dataset_name": dataset.get("filename", "Dataset"),
        "user_id": user_id,
        "status": "queued",
        "stage": "queued",
        "progress_pct": 0,
        "current_message": "Analysis queued for execution...",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await AnalysisRunRepository.create(run_record)
    await AuditRepository.log_event("ANALYSIS_STARTED", {"run_id": run_id, "dataset_id": dataset_id}, user_id)

    background_tasks.add_task(
        ExecutionPipeline.run_analysis,
        run_id,
        dataset_id,
        cleaned_path,
        dataset.get("columns", []),
        dataset.get("quality_score", {})
    )

    return {
        "success": True,
        "run_id": run_id,
        "status": "queued",
        "message": "Dual autonomous agents scheduled for execution."
    }


@router.post("/start/{dataset_id}")
async def start_analysis(
    dataset_id: str,
    background_tasks: BackgroundTasks,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    return await _build_and_queue_analysis(dataset_id, background_tasks, user_payload)

@router.get("/{run_id}/status")
async def get_analysis_status(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    return {
        "run_id": run_id,
        "status": run.get("status", "unknown"),
        "stage": run.get("stage", "unknown"),
        "progress_pct": run.get("progress_pct", 0),
        "current_message": run.get("current_message", ""),
        "error_message": run.get("error_message")
    }

@router.get("/{run_id}/results")
async def get_analysis_results(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    if run.get("status") == "running" or run.get("status") == "queued":
        return {
            "status": run.get("status"),
            "stage": run.get("stage"),
            "progress_pct": run.get("progress_pct"),
            "message": "Analysis is currently processing."
        }

    if run.get("status") == "failed":
        raise HTTPException(
            status_code=500,
            detail=run.get("error_message", "Analysis execution failed.")
        )

    return run.get("result", {})

@router.post("/re-run/{run_id}")
async def rerun_analysis(
    run_id: str,
    background_tasks: BackgroundTasks,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    old_run = await AnalysisRunRepository.get_by_id(run_id)
    if not old_run:
        raise HTTPException(status_code=404, detail="Original analysis run not found.")
    if old_run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    return await _build_and_queue_analysis(old_run["dataset_id"], background_tasks, user_payload)
