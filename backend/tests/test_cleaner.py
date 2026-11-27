import pandas as pd
import numpy as np
from backend.processing.cleaner import AutomatedDataCleaner

def test_automated_cleaning_and_roles():
    raw_df = pd.DataFrame({
        "Cust_ID": [f"ID_{i}" for i in range(50)],
        "Revenue_USD": ["$1,000.50", "$2,500.00", "$3,100.20", np.nan] * 12 + ["$1,000.50", "$2,500.00"],
        "Is_Active": ["Yes", "No", "Yes", "No"] * 12 + ["Yes", "No"],
        "Category": ["Electronics", "Furniture", "Supplies", "Electronics"] * 12 + ["Electronics", "Furniture"],
        "Completely_Empty": [np.nan] * 50
    })

    cleaned_df, lineage, columns_meta, quality_score = AutomatedDataCleaner.clean_dataset(raw_df)

    assert "Completely_Empty" not in cleaned_df.columns
    assert len(lineage) > 0
    assert quality_score["overall_score"] > 50

    # Verify Revenue_USD was coerced to float
    rev_meta = next(c for c in columns_meta if c["name"] == "Revenue_USD")
    assert rev_meta["physical_type"] in ["float", "integer"]
    assert rev_meta["semantic_role"] in ["monetary", "metric"]
