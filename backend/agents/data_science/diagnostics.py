import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional

class ModelDiagnosticsEngine:
    @staticmethod
    def run_diagnostics(
        df: pd.DataFrame,
        problem_type: str,
        target_col: Optional[str],
        feature_cols: List[str],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        diagnostics = {
            "overfitting_risk": "Low",
            "leakage_risk": "None Detected",
            "class_imbalance": "Balanced",
            "checks": []
        }

        # 1. Leakage Check
        if target_col and problem_type in ["Classification", "Regression"]:
            target_series = pd.to_numeric(df[target_col], errors="coerce") if problem_type == "Regression" else df[target_col]
            for col in feature_cols:
                if pd.api.types.is_numeric_dtype(df[col]) and pd.api.types.is_numeric_dtype(target_series):
                    corr = df[[col, target_col]].dropna().corr().iloc[0, 1]
                    if abs(corr) > 0.98:
                        diagnostics["leakage_risk"] = f"High Risk: Feature '{col}' has extreme correlation ({corr:.2f}) with target."
                        diagnostics["checks"].append({
                            "type": "Data Leakage",
                            "severity": "Warning",
                            "message": f"Feature '{col}' is nearly collinear with '{target_col}'. Verify this is not a duplicate/pre-outcome variable."
                        })

        # 2. Overfitting Check based on primary metric
        if "accuracy" in metrics:
            acc = metrics["accuracy"]
            if acc >= 0.99 and len(df) > 50:
                diagnostics["overfitting_risk"] = "Potential Overfitting (Accuracy >= 99%)"
                diagnostics["checks"].append({
                    "type": "Generalization",
                    "severity": "Notice",
                    "message": "Model achieved near-perfect accuracy. Cross-validation advised to ensure real-world robustness."
                })
        elif "r2_score" in metrics:
            r2 = metrics["r2_score"]
            if r2 >= 0.99 and len(df) > 50:
                diagnostics["overfitting_risk"] = "Potential Overfitting (R² >= 0.99)"

        # 3. Class Imbalance Check
        if problem_type == "Classification" and target_col:
            val_counts = df[target_col].value_counts(normalize=True)
            if not val_counts.empty and val_counts.iloc[0] > 0.85:
                diagnostics["class_imbalance"] = f"Severe Imbalance: Dominant class represents {val_counts.iloc[0]*100:.1f}% of data."
                diagnostics["checks"].append({
                    "type": "Class Distribution",
                    "severity": "Warning",
                    "message": f"Target is skewed towards dominant class. F1-score and PR-AUC used instead of naive accuracy."
                })

        return diagnostics
