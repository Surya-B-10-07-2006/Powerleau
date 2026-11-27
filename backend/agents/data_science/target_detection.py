import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional

class ProblemDetector:
    @staticmethod
    def detect_problem_and_target(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Tuple[str, Optional[str], List[str], Optional[str]]:
        """
        Determines problem type: 'Classification', 'Regression', 'Clustering', 'Anomaly Detection'.
        Identifies target variable, feature variables, and reason.
        """
        n_rows = len(df)
        if n_rows < 15:
            return "None", None, [], "Dataset contains fewer than 15 records, insufficient for statistical machine learning."

        # Exclude identifiers and pure datetime from candidate targets/features
        non_id_cols = [c for c in columns_meta if c["semantic_role"] != "identifier"]
        if len(non_id_cols) < 2:
            return "Anomaly Detection", None, [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"]], "Insufficient attributes for supervised modeling; defaulting to unsupervised anomaly detection."

        # 1. Look for explicit target candidates
        explicit_target_names = ["target", "label", "churn", "churned", "default", "outcome", "converted", "status", "class", "risk_level", "fraud", "is_churn", "purchased"]
        target_candidate = None

        for c in non_id_cols:
            c_low = c["name"].lower()
            if any(c_low == t or c_low.startswith(f"{t}_") or c_low.endswith(f"_{t}") for t in explicit_target_names):
                target_candidate = c
                break

        # 2. If no explicit name match, search by semantic properties
        if not target_candidate:
            # Check for boolean or binary columns (ideal for binary classification)
            for c in non_id_cols:
                if c["unique_count"] == 2 and c["null_percentage"] < 20:
                    target_candidate = c
                    break

        if not target_candidate:
            # Check for key metrics (price, profit, sales, total) for regression
            for c in non_id_cols:
                if c["semantic_role"] in ["monetary", "metric"] and c["physical_type"] in ["integer", "float"] and c["unique_count"] > 10:
                    target_candidate = c
                    break

        # 3. Determine problem type based on target candidate
        if target_candidate:
            target_col = target_candidate["name"]
            unique_cnt = target_candidate["unique_count"]
            phys_type = target_candidate["physical_type"]

            # Select features (all non-target, non-identifier columns with reasonable cardinality)
            features = []
            for c in non_id_cols:
                if c["name"] == target_col:
                    continue
                if c["semantic_role"] == "datetime":
                    continue
                # Exclude ultra-high cardinality string columns
                if c["physical_type"] == "string" and c["unique_count"] > min(50, n_rows * 0.7):
                    continue
                features.append(c["name"])

            if len(features) == 0:
                # No suitable features
                num_features = [c["name"] for c in non_id_cols if c["physical_type"] in ["integer", "float"] and c["name"] != target_col]
                features = num_features

            if len(features) >= 1:
                # Classification vs Regression
                if phys_type in ["boolean", "string"] or unique_cnt <= 10:
                    return "Classification", target_col, features, None
                elif phys_type in ["integer", "float"] and unique_cnt > 10:
                    return "Regression", target_col, features, None

        # 4. Fallback to unsupervised Clustering if numeric columns exist
        numeric_cols = [c["name"] for c in non_id_cols if c["physical_type"] in ["integer", "float"]]
        if len(numeric_cols) >= 2:
            return "Clustering", None, numeric_cols[:6], None

        return "Anomaly Detection", None, numeric_cols[:4] if numeric_cols else [], None
