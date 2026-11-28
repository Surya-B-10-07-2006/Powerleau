import os
import time
import pandas as pd
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from typing import Dict, Any
from backend.database.repositories import AnalysisRunRepository, DatasetRepository
from backend.security.firebase_auth import get_current_user
from backend.exports.pdf_exporter import PDFReportExporter
from backend.exports.pptx_exporter import PPTXReportExporter
from backend.exports.csv_xlsx_exporter import DataFileExporter
from backend.exports.powerbi_bundle import PowerBIBundleExporter
from backend.utils.config import settings

router = APIRouter(prefix="/api/exports", tags=["Exports"])

_EXPORT_TTL_SECONDS = 3600  # 1 hour


def _cleanup_expired_exports(directory: str, ttl: int = _EXPORT_TTL_SECONDS) -> None:
    """Delete export files older than ttl seconds, skip .gitkeep."""
    now = time.time()
    try:
        for entry in os.scandir(directory):
            if entry.is_file() and entry.name != ".gitkeep":
                if now - entry.stat().st_mtime > ttl:
                    try:
                        os.remove(entry.path)
                    except OSError:
                        pass
            elif entry.is_dir():
                _cleanup_expired_exports(entry.path, ttl)
    except OSError:
        pass


async def _get_authorized_run(run_id: str, user_payload: Dict[str, Any]):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")
    return run


def _get_user_export_dir(user_id: str) -> str:
    user_dir = os.path.join(settings.EXPORTS_DIR, user_id)
    os.makedirs(user_dir, exist_ok=True)
    # Scope cleanup to this user's directory only — avoids scanning the entire
    # exports tree on every request and touching other users' files.
    _cleanup_expired_exports(user_dir)
    return user_dir

@router.get("/{run_id}/pdf")
async def export_pdf(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    filename = f"PowerLeau_Executive_Report_{run_id}.pdf"
    # amazonq-ignore-next-line
    out_path = os.path.join(_get_user_export_dir(user_payload["sub"]), filename)
    PDFReportExporter.generate_report(run, out_path)
    # amazonq-ignore-next-line
    return FileResponse(out_path, media_type="application/pdf", filename=filename)

@router.get("/{run_id}/pptx")
async def export_pptx(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    filename = f"PowerLeau_Presentation_{run_id}.pptx"
    # amazonq-ignore-next-line
    out_path = os.path.join(_get_user_export_dir(user_payload["sub"]), filename)
    PPTXReportExporter.generate_presentation(run, out_path)
    # amazonq-ignore-next-line
    return FileResponse(out_path, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation", filename=filename)

@router.get("/{run_id}/cleaned-csv")
async def export_cleaned_csv(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset or not os.path.exists(dataset.get("cleaned_path", "")):
        raise HTTPException(status_code=404, detail="Cleaned dataset not found.")

    df = pd.read_parquet(dataset["cleaned_path"])
    filename = f"Cleaned_{dataset.get('filename', 'dataset')}.csv"
    # amazonq-ignore-next-line
    out_path = os.path.join(_get_user_export_dir(user_payload["sub"]), filename)
    DataFileExporter.export_cleaned_csv(df, out_path)
    # amazonq-ignore-next-line
    return FileResponse(out_path, media_type="text/csv", filename=filename)

@router.get("/{run_id}/cleaned-xlsx")
async def export_cleaned_xlsx(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset or not os.path.exists(dataset.get("cleaned_path", "")):
        raise HTTPException(status_code=404, detail="Cleaned dataset not found.")

    df = pd.read_parquet(dataset["cleaned_path"])
    filename = f"PowerLeau_Cleaned_Bundle_{run_id}.xlsx"
    # amazonq-ignore-next-line
    out_path = os.path.join(_get_user_export_dir(user_payload["sub"]), filename)
    DataFileExporter.export_excel_bundle(
        df,
        dataset.get("columns", []),
        dataset.get("cleaning_lineage", []),
        out_path
    )
    # amazonq-ignore-next-line
    return FileResponse(out_path, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=filename)

@router.get("/{run_id}/powerbi")
async def export_powerbi_bundle(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset:
        raise HTTPException(status_code=404, detail="Associated dataset not found.")
    filename = f"PowerLeau_PowerBI_Assets_{run_id}.zip"
    # amazonq-ignore-next-line
    out_path = os.path.join(_get_user_export_dir(user_payload["sub"]), filename)
    PowerBIBundleExporter.generate_bundle(
        dataset_name=dataset.get("filename", "Dataset"),
        columns_meta=dataset.get("columns", []),
        analyst_result=run["result"].get("data_analyst", {}),
        output_zip_path=out_path
    )
    # amazonq-ignore-next-line
    return FileResponse(out_path, media_type="application/zip", filename=filename)
