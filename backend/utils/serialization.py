from datetime import date, datetime
import math
from typing import Any

import numpy as np
import pandas as pd


def to_native(value: Any) -> Any:
    """Recursively convert scientific Python values to BSON/JSON-native values."""
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.ndarray):
        return to_native(value.tolist())
    if isinstance(value, np.generic):
        return to_native(value.item())
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if isinstance(value, pd.Series):
        return to_native(value.tolist())
    if isinstance(value, pd.DataFrame):
        return to_native(value.to_dict(orient="records"))
    if isinstance(value, dict):
        return {str(key): to_native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_native(item) for item in value]
    if hasattr(value, "model_dump"):
        return to_native(value.model_dump())
    return value
