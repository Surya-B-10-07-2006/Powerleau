import os
import tempfile
import pandas as pd
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from typing import Dict, Any
from backend.database.repositories import AnalysisRunRepository, DatasetRepository, ExportRepository
from backend.security.tokens import get_current_user
from backend.exports.pdf_exporter import PDFReportExporter
from backend.exports.pptx_exporter import PPTXReportExporter
from backend.exports.csv_xlsx_exporter import DataFileExporter
from backend.exports.powerbi_bundle import PowerBIBundleExporter

router = APIRouter(prefix="/api/exports", tags=["Exports"])


async def _get_authorized_run(run_id: str, user_payload: Dict[str, Any]):
    run = await AnalysisRunRepository.get_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Analysis run not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")
    return run


async def _load_cleaned_df(dataset: Dict[str, Any]) -> pd.DataFrame:
    cleaned_path = dataset.get("cleaned_path", "")
    if cleaned_path and os.path.exists(cleaned_path):
        return pd.read_parquet(cleaned_path)
    blob = await DatasetRepository.get_cleaned_blob(dataset["id"])
    if not blob:
        raise HTTPException(status_code=404, detail="Cleaned dataset not found.")
    fd, tmp_path = tempfile.mkstemp(suffix=".parquet")
    os.close(fd)
    try:
        with open(tmp_path, "wb") as f:
            f.write(blob)
        return pd.read_parquet(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


async def _respond_and_record(local_path: str, user_id: str, run_id: str, filename: str, media_type: str, export_type: str) -> Response:
    try:
        with open(local_path, "rb") as f:
            data = f.read()
        await ExportRepository.create({
            "user_id": user_id,
            "run_id": run_id,
            "filename": filename,
            "format": export_type,
            "size_bytes": len(data),
        })
        return Response(
            content=data,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    finally:
        if os.path.exists(local_path):
            try:
                os.remove(local_path)
            except OSError:
                pass

@router.get("/{run_id}/pdf")
async def export_pdf(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    filename = f"PowerLeau_Executive_Report_{run_id}.pdf"
    fd, out_path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    PDFReportExporter.generate_report(run, out_path)
    return await _respond_and_record(out_path, user_payload["sub"], run_id, filename, "application/pdf", "pdf")

@router.get("/{run_id}/pptx")
async def export_pptx(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    filename = f"PowerLeau_Presentation_{run_id}.pptx"
    fd, out_path = tempfile.mkstemp(suffix=".pptx")
    os.close(fd)
    PPTXReportExporter.generate_presentation(run, out_path)
    return await _respond_and_record(
        out_path, user_payload["sub"], run_id, filename,
        "application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx"
    )

@router.get("/{run_id}/cleaned-csv")
async def export_cleaned_csv(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset:
        raise HTTPException(status_code=404, detail="Cleaned dataset not found.")

    df = await _load_cleaned_df(dataset)
    filename = f"Cleaned_{dataset.get('filename', 'dataset')}.csv"
    fd, out_path = tempfile.mkstemp(suffix=".csv")
    os.close(fd)
    DataFileExporter.export_cleaned_csv(df, out_path)
    return await _respond_and_record(out_path, user_payload["sub"], run_id, filename, "text/csv", "cleaned_csv")

@router.get("/{run_id}/cleaned-xlsx")
async def export_cleaned_xlsx(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset:
        raise HTTPException(status_code=404, detail="Cleaned dataset not found.")

    df = await _load_cleaned_df(dataset)
    filename = f"PowerLeau_Cleaned_Bundle_{run_id}.xlsx"
    fd, out_path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    DataFileExporter.export_excel_bundle(
        df,
        dataset.get("columns", []),
        dataset.get("cleaning_lineage", []),
        out_path
    )
    return await _respond_and_record(
        out_path, user_payload["sub"], run_id, filename,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "cleaned_xlsx"
    )

@router.get("/{run_id}/powerbi")
async def export_powerbi_bundle(run_id: str, user_payload: Dict[str, Any] = Depends(get_current_user)):
    run = await _get_authorized_run(run_id, user_payload)
    if not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis results not available.")

    dataset = await DatasetRepository.get_by_id(run.get("dataset_id"))
    if not dataset:
        raise HTTPException(status_code=404, detail="Associated dataset not found.")
    filename = f"PowerLeau_PowerBI_Assets_{run_id}.zip"
    fd, out_path = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    PowerBIBundleExporter.generate_bundle(
        dataset_name=dataset.get("filename", "Dataset"),
        columns_meta=dataset.get("columns", []),
        analyst_result=run["result"].get("data_analyst", {}),
        output_zip_path=out_path
    )
    return await _respond_and_record(
        out_path, user_payload["sub"], run_id, filename, "application/zip", "powerbi"
    )
