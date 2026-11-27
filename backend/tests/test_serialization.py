import json

import numpy as np
import pandas as pd
from bson import BSON

from backend.evidence.engine import EvidenceEngine
from backend.utils.serialization import to_native


def test_to_native_converts_nested_numpy_and_pandas_values():
    payload = {
        "integer": np.int64(7),
        "float": np.float64(2.5),
        "boolean": np.bool_(True),
        "non_finite": np.float64(np.nan),
        "array": np.array([np.int64(1), np.float64(2.0)]),
        "timestamp": pd.Timestamp("2026-09-19"),
        "nested": {"missing": pd.NA},
    }

    native = to_native(payload)

    assert native == {
        "integer": 7,
        "float": 2.5,
        "boolean": True,
        "non_finite": None,
        "array": [1, 2.0],
        "timestamp": "2026-09-19T00:00:00",
        "nested": {"missing": None},
    }
    json.dumps(native, allow_nan=False)
    BSON.encode(native)


def test_evidence_registry_is_bson_and_json_serializable():
    evidence = EvidenceEngine()
    evidence.register_evidence(
        metric_name="Array metric",
        source_columns=["value"],
        calculation_formula="ARRAY_TEST",
        aggregation_method="Test",
        sample_values=[np.int64(1), np.float64(2.5)],
        calculated_value=np.array([np.int64(3), np.int64(4)]),
    )

    native = evidence.to_dict()

    json.dumps(native, allow_nan=False)
    BSON.encode(native)
