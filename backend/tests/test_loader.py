import os
import tempfile
import pandas as pd
import pytest
from backend.ingestion.loader import UniversalDatasetLoader

def test_csv_loading():
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
        f.write("CustomerID,Age,AnnualIncome,SpendingScore\n1,19,15000,39\n2,21,15000,81\n3,20,16000,6\n")
        f_path = f.name

    try:
        df, meta = UniversalDatasetLoader.load_file(f_path)
        assert len(df) == 3
        assert len(df.columns) == 4
        assert meta["format"] == "CSV"
    finally:
        if os.path.exists(f_path):
            os.remove(f_path)

def test_json_loading():
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        f.write('[{"A": 1, "B": "X"}, {"A": 2, "B": "Y"}]')
        f_path = f.name

    try:
        df, meta = UniversalDatasetLoader.load_file(f_path)
        assert len(df) == 2
        assert meta["format"] == "JSON"
    finally:
        if os.path.exists(f_path):
            os.remove(f_path)
