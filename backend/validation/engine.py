import numpy as np
import pandas as pd
from typing import Dict, Any, List

class ValidationEngine:
    @staticmethod
    def validate_metric(source_series: pd.Series, calculated_value: float, operation: str) -> Dict[str, Any]:
        s = pd.to_numeric(source_series, errors="coerce").dropna()
        if s.empty:
            return {"is_valid": False, "confidence": 0.0, "reason": "Series contains no valid numeric entries."}

        expected: float = 0.0
        if operation == "sum":
            expected = float(s.sum())
        elif operation == "mean":
            expected = float(s.mean())
        elif operation == "median":
            expected = float(s.median())
        elif operation == "min":
            expected = float(s.min())
        elif operation == "max":
            expected = float(s.max())
        elif operation == "count":
            expected = float(len(s))

        is_close = np.isclose(expected, calculated_value, rtol=1e-3, atol=1e-3)
        return {
            "is_valid": bool(is_close),
            "expected_value": round(expected, 4),
            "calculated_value": round(calculated_value, 4),
            "confidence": 1.0 if is_close else 0.5,
            "verification_status": "Verified" if is_close else "Discrepancy"
        }

    @staticmethod
    def validate_correlation(series_a: pd.Series, series_b: pd.Series, r_val: float) -> Dict[str, Any]:
        a = pd.to_numeric(series_a, errors="coerce")
        b = pd.to_numeric(series_b, errors="coerce")
        valid = a.notna() & b.notna()
        a_clean = a[valid]
        b_clean = b[valid]

        if len(a_clean) < 3:
            return {
                "is_valid": False,
                "confidence": 0.0,
                "verification_status": "Insufficient_Data",
                "reason": "Need at least 3 paired observations to validate correlation."
            }

        expected_r = float(np.corrcoef(a_clean, b_clean)[0, 1])
        is_close = np.isclose(expected_r, r_val, atol=1e-3)
        return {
            "is_valid": bool(is_close),
            "expected_value": round(expected_r, 4),
            "calculated_value": round(r_val, 4),
            "confidence": 0.95 if is_close else 0.0,
            "verification_status": "Verified" if is_close else "Discrepancy"
        }
