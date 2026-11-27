import hashlib
import json
from pathlib import Path
from typing import Tuple, Dict, Any
import pandas as pd
from backend.utils.logger import logger
from backend.utils.config import settings

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".parquet"}

class UniversalDatasetLoader:
    @staticmethod
    def compute_sha256(file_path: str) -> str:
        sha256 = hashlib.sha256()
        # amazonq-ignore-next-line
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def load_file(file_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        # amazonq-ignore-next-line
        # amazonq-ignore-next-line
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file format: '{ext}'. Supported formats: CSV, XLSX, JSON, PARQUET")

        file_size = path.stat().st_size
        sha256_hash = UniversalDatasetLoader.compute_sha256(file_path)

        df: pd.DataFrame | None = None
        detected_format = ext.lstrip(".").upper()

        try:
            if ext == ".csv":
                # Try UTF-8 with separator auto-detection
                try:
                    df = pd.read_csv(file_path, sep=None, engine="python", encoding="utf-8")
                except Exception:
                    # Fallback to latin-1 / cp1252 if utf-8 fails
                    df = pd.read_csv(file_path, sep=None, engine="python", encoding="latin1")

            elif ext in {".xlsx", ".xls"}:
                df = pd.read_excel(file_path)

            elif ext == ".json":
                try:
                    df = pd.read_json(file_path)
                except ValueError:
                    # Try json lines format
                    df = pd.read_json(file_path, lines=True)

            elif ext == ".parquet":
                df = pd.read_parquet(file_path)

        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            raise ValueError(f"Malformed or unreadable {detected_format} dataset: {str(e)}")

        if df is None or df.empty:
            raise ValueError(f"The uploaded {detected_format} file contains no readable records.")

        # Clean raw column names (trim whitespace, convert to string, avoid completely empty column names)
        cleaned_columns = []
        for i, col in enumerate(df.columns):
            c_str = str(col).strip()
            if not c_str:
                c_str = f"column_{i+1}"
            cleaned_columns.append(c_str)
        df.columns = cleaned_columns

        metadata = {
            "file_path": file_path,
            "filename": path.name,
            "file_size": file_size,
            "sha256": sha256_hash,
            "format": detected_format,
            "raw_rows": int(len(df)),
            "raw_cols": int(len(df.columns))
        }

        logger.info(f"Loaded dataset '{metadata['filename']}': {metadata['raw_rows']} rows, {metadata['raw_cols']} cols ({metadata['format']})")
        return df, metadata
