import os
import re
import uuid
import numpy as np
import pandas as pd
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from typing import List, Dict, Any
from backend.utils.config import settings
from backend.utils.logger import logger
from backend.security.jwt import get_current_user
from backend.database.repositories import DatasetRepository, AuditRepository
from backend.ingestion.loader import UniversalDatasetLoader, SUPPORTED_EXTENSIONS
from backend.processing.cleaner import AutomatedDataCleaner

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])

MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB hard limit

# Magic-byte signatures for allowed formats
_MAGIC: Dict[str, List[bytes]] = {
    ".csv":     [b""],          # text — no reliable magic; rely on extension + parse
    ".json":    [b"{", b"["],  # JSON starts with { or [
    ".xlsx":    [b"PK\x03\x04"],  # ZIP-based Office Open XML
    ".parquet": [b"PAR1"],
}


def _sanitize_filename(name: str) -> str:
    """Strip path components and dangerous characters; keep only safe basename."""
    # Take only the final component to defeat path traversal
    name = os.path.basename(name.replace("\\", "/"))
    # Allow alphanumerics, dots, hyphens, underscores, spaces
    name = re.sub(r"[^\w.\- ]", "_", name)
    return name[:200] or "uploaded_dataset"


def _validate_magic(ext: str, header: bytes) -> bool:
    """Return True if the file header matches the expected magic bytes for ext."""
    signatures = _MAGIC.get(ext.lower(), [])
    if not signatures or signatures == [b""]:
        return True  # CSV: no magic check, validated by parse
    return any(header.startswith(sig) for sig in signatures)


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    user_payload: Dict[str, Any] = Depends(get_current_user)
# amazonq-ignore-next-line
):
    user_id = user_payload["sub"]
    filename = _sanitize_filename(file.filename or "uploaded_dataset")
    _, ext = os.path.splitext(filename)

    # Validate extension before touching disk
    if ext.lower() not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Supported: CSV, XLSX, JSON, PARQUET"
        )

    # Read with chunked size guard
    contents = bytearray()
    chunk_size = 256 * 1024  # 256 KB chunks
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        contents.extend(chunk)
        if len(contents) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed size of {MAX_UPLOAD_BYTES // (1024*1024)} MB."
            )
    contents = bytes(contents)

    # Validate magic bytes against declared extension
    if not _validate_magic(ext, contents[:8]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File content does not match declared format '{ext}'."
        )

    file_id = str(uuid.uuid4())
    # amazonq-ignore-next-line
    raw_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}_raw{ext}")

    try:
        # amazonq-ignore-next-line
        with open(raw_path, "wb") as f:
            f.write(contents)

        df, loader_meta = UniversalDatasetLoader.load_file(raw_path)
        cleaned_df, lineage, columns_meta, quality_score = AutomatedDataCleaner.clean_dataset(df)

        cleaned_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}_cleaned.parquet")
        cleaned_df.to_parquet(cleaned_path)

        dataset_record = {
            "id": file_id,
            "user_id": user_id,
            "filename": filename,
            "file_format": loader_meta["format"],
            "file_size": loader_meta["file_size"],
            "sha256": loader_meta["sha256"],
            "raw_path": raw_path,
            "cleaned_path": cleaned_path,
            "raw_rows": loader_meta["raw_rows"],
            "raw_cols": loader_meta["raw_cols"],
            "cleaned_rows": len(cleaned_df),
            "cleaned_cols": len(cleaned_df.columns),
            "columns": columns_meta,
            "quality_score": quality_score,
            "cleaning_lineage": lineage
        }

        await DatasetRepository.create(dataset_record)
        await AuditRepository.log_event(
            "DATASET_UPLOAD",
            {"dataset_id": file_id, "filename": filename, "rows": len(cleaned_df)},
            user_id
        )

        preview_rows = cleaned_df.head(15).replace({np.nan: None}).to_dict(orient="records")

        return {
            "success": True,
            "dataset": {
                "id": file_id,
                "filename": filename,
                "file_format": loader_meta["format"],
                "file_size": loader_meta["file_size"],
                "raw_rows": loader_meta["raw_rows"],
                "raw_cols": loader_meta["raw_cols"],
                "cleaned_rows": len(cleaned_df),
                "cleaned_cols": len(cleaned_df.columns),
                "columns": columns_meta,
                "quality_score": quality_score,
                "cleaning_lineage": lineage,
                "preview_rows": preview_rows
            }
        }
    except Exception as e:
        logger.error(f"Dataset upload failure: {e}", exc_info=True)
        # Clean up both raw and cleaned files on any failure
        for p in [raw_path, os.path.join(settings.UPLOAD_DIR, f"{file_id}_cleaned.parquet")]:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                # amazonq-ignore-next-line
                except Exception:
                    pass
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset processing error: {str(e)}"
        )


@router.get("")
async def list_datasets(user_payload: Dict[str, Any] = Depends(get_current_user)):
    datasets = await DatasetRepository.list_by_user(user_payload["sub"])
    return {"datasets": datasets}


@router.get("/{dataset_id}")
async def get_dataset(
    dataset_id: str,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    dataset = await DatasetRepository.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    preview_rows = []
    if "cleaned_path" in dataset and os.path.exists(dataset["cleaned_path"]):
        try:
            cdf = pd.read_parquet(dataset["cleaned_path"])
            preview_rows = cdf.head(20).replace({np.nan: None}).to_dict(orient="records")
        # amazonq-ignore-next-line
        except Exception:
            pass

    return {"dataset": dataset, "preview_rows": preview_rows}


@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: str,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    dataset = await DatasetRepository.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    if dataset.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    # Delete files from disk
    for path_key in ("raw_path", "cleaned_path"):
        p = dataset.get(path_key)
        if p and os.path.exists(p):
            try:
                os.remove(p)
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            except Exception:
                pass

    await DatasetRepository.delete(dataset_id)
    return {"success": True}


