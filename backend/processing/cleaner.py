import re
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, timezone
from backend.utils.logger import logger

class AutomatedDataCleaner:
    @staticmethod
    def detect_column_types_and_roles(df: pd.DataFrame) -> List[Dict[str, Any]]:
        columns_meta = []
        n_rows = len(df)

        for col in df.columns:
            series = df[col]
            non_nulls = series.dropna()
            null_count = int(series.isnull().sum())
            null_pct = float((null_count / n_rows * 100) if n_rows > 0 else 0)
            unique_count = int(series.nunique(dropna=True))
            unique_ratio = float((unique_count / n_rows) if n_rows > 0 else 0)

            # Sample values for inspection
            sample_vals = [x if not pd.isna(x) else None for x in non_nulls.head(5).tolist()]

            # Determine Physical Type
            physical_type = "string"
            if pd.api.types.is_bool_dtype(series):
                physical_type = "boolean"
            elif pd.api.types.is_integer_dtype(series):
                physical_type = "integer"
            elif pd.api.types.is_float_dtype(series):
                physical_type = "float"
            elif pd.api.types.is_datetime64_any_dtype(series):
                physical_type = "datetime"
            else:
                # Test if string series can be parsed as numeric or datetime
                str_sample = non_nulls.astype(str).str.strip().head(100)
                if len(str_sample) > 0:
                    # Check boolean strings
                    bool_matches = str_sample.str.lower().isin(["true", "false", "yes", "no", "y", "n", "1", "0"])
                    if bool_matches.mean() > 0.9 and unique_count <= 4:
                        physical_type = "boolean"
                    else:
                        # Check numeric with currency or percent cleaning
                        cleaned_num = str_sample.str.replace(r"[\$€£₹%]", "", regex=True).str.replace(",", "")
                        is_num = pd.to_numeric(cleaned_num, errors="coerce").notnull()
                        if is_num.mean() > 0.85:
                            # Check if integer or float
                            num_vals = pd.to_numeric(cleaned_num[is_num], errors="coerce")
                            if (num_vals % 1 == 0).all():
                                physical_type = "integer"
                            else:
                                physical_type = "float"
                        else:
                            # Check date
                            try:
                                parsed_dates = pd.to_datetime(str_sample, errors="coerce", format="mixed")
                                if parsed_dates.notnull().mean() > 0.75:
                                    physical_type = "datetime"
                            # amazonq-ignore-next-line
                            except Exception:
                                pass

            # Determine Semantic Role
            col_lower = str(col).lower()
            semantic_role = "dimension"

            # 1. Identifier
            if (unique_ratio > 0.95 and n_rows > 30 and physical_type in ["string", "integer"]) or \
               any(k in col_lower for k in ["_id", "id_", "identifier", "uuid", "guid", "code", "cust_no", "account_num"]):
                semantic_role = "identifier"

            # 2. Date / Timestamp
            elif physical_type == "datetime" or (physical_type in ["string", "object"] and any(k in col_lower for k in ["date", "time", "timestamp", "year", "month", "day", "created_at", "updated_at"])):
                semantic_role = "datetime"

            # 3. Numeric roles: metric, monetary, percentage, count
            elif physical_type in ["integer", "float"]:
                if any(k in col_lower for k in ["price", "cost", "revenue", "sales", "salary", "profit", "fee", "amount", "budget", "spend", "charge", "$", "eur", "usd", "inr"]):
                    semantic_role = "monetary"
                elif any(k in col_lower for k in ["percent", "pct", "rate", "ratio", "share", "margin", "%"]):
                    semantic_role = "percentage"
                elif any(k in col_lower for k in ["count", "quantity", "qty", "volume", "units", "items", "number_of"]):
                    semantic_role = "count"
                else:
                    semantic_role = "metric"

            # 4. Target candidates
            elif any(k in col_lower for k in ["target", "churn", "label", "outcome", "converted", "default", "status", "class", "risk_level"]):
                semantic_role = "target_candidate"

            # 5. Categorical vs Text
            elif physical_type in ["string", "boolean"]:
                if unique_count <= min(50, int(n_rows * 0.5)):
                    semantic_role = "category"
                else:
                    semantic_role = "text"

            # Basic statistics
            stats = {}
            if physical_type in ["integer", "float"] and len(non_nulls) > 0:
                num_s = pd.to_numeric(non_nulls, errors="coerce").dropna()
                if not num_s.empty:
                    stats = {
                        "min": float(num_s.min()),
                        "max": float(num_s.max()),
                        "mean": float(num_s.mean()),
                        "median": float(num_s.median()),
                        "std": float(num_s.std()) if len(num_s) > 1 else 0.0,
                        "q25": float(num_s.quantile(0.25)),
                        "q75": float(num_s.quantile(0.75))
                    }
            elif physical_type == "category" or semantic_role == "category":
                top_cats = non_nulls.value_counts().head(5).to_dict()
                stats = {"top_categories": {str(k): int(v) for k, v in top_cats.items()}}

            columns_meta.append({
                "name": col,
                "physical_type": physical_type,
                "semantic_role": semantic_role,
                "null_count": null_count,
                "null_percentage": round(null_pct, 2),
                "unique_count": unique_count,
                "unique_ratio": round(unique_ratio, 4),
                "sample_values": sample_vals,
                "statistics": stats
            })

        return columns_meta

    @staticmethod
    def calculate_quality_score(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Dict[str, Any]:
        n_rows = len(df)
        n_cols = len(df.columns)
        if n_rows == 0 or n_cols == 0:
            return {"overall_score": 0.0, "completeness_score": 0.0, "uniqueness_score": 0.0, "validity_score": 0.0, "consistency_score": 0.0, "grade": "F", "issues": [], "recommendations": []}

        # Completeness (missing value proportion)
        total_cells = n_rows * n_cols
        total_nulls = int(df.isnull().sum().sum())
        completeness = max(0.0, 100.0 - (total_nulls / total_cells * 100.0))

        # Uniqueness (duplicate rows)
        dup_rows = int(df.duplicated().sum())
        uniqueness = max(0.0, 100.0 - (dup_rows / n_rows * 100.0))

        # Validity (ratio of columns without high nulls or type violations)
        valid_cols = sum(1 for c in columns_meta if c["null_percentage"] < 50.0)
        validity = (valid_cols / n_cols) * 100.0

        # Consistency (constant or extreme cardinality checks)
        consistent_cols = sum(1 for c in columns_meta if 1 < c["unique_count"] < n_rows)
        consistency = (consistent_cols / n_cols) * 100.0 if n_cols > 0 else 100.0

        overall = round((completeness * 0.35) + (uniqueness * 0.25) + (validity * 0.25) + (consistency * 0.15), 1)

        grade = "A" if overall >= 90 else ("B" if overall >= 80 else ("C" if overall >= 70 else ("D" if overall >= 60 else "F")))

        issues = []
        recommendations = []
        if total_nulls > 0:
            issues.append({"type": "missing_values", "description": f"Dataset contains {total_nulls} missing cells across {n_cols} columns."})
            recommendations.append("Apply automated imputation for numeric and categorical attributes.")
        if dup_rows > 0:
            issues.append({"type": "duplicate_rows", "description": f"Detected {dup_rows} exact duplicate rows."})
            recommendations.append(f"Deduplicate {dup_rows} redundant records to maintain analytical fidelity.")
        
        for c in columns_meta:
            if c["null_percentage"] > 70.0:
                issues.append({"type": "sparse_column", "column": c["name"], "description": f"Column '{c['name']}' is {c['null_percentage']}% null."})
                recommendations.append(f"Consider dropping sparse column '{c['name']}'.")
            if c["unique_count"] == 1 and n_rows > 1:
                issues.append({"type": "zero_variance", "column": c["name"], "description": f"Column '{c['name']}' has zero variance (single value)."})

        return {
            "overall_score": overall,
            "completeness_score": round(completeness, 1),
            "uniqueness_score": round(uniqueness, 1),
            "validity_score": round(validity, 1),
            "consistency_score": round(consistency, 1),
            "grade": grade,
            "issues": issues,
            "recommendations": recommendations
        }

    @staticmethod
    def clean_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
        cleaned_df = df.copy()
        lineage: List[Dict[str, Any]] = []

        initial_rows = len(cleaned_df)
        initial_cols = len(cleaned_df.columns)

        # 1. Deduplication
        dup_count = int(cleaned_df.duplicated().sum())
        if dup_count > 0:
            cleaned_df = cleaned_df.drop_duplicates()
            lineage.append({
                "step_name": "Deduplication",
                "action_type": "drop_row",
                "before_stats": {"row_count": initial_rows},
                "after_stats": {"row_count": len(cleaned_df), "removed_duplicates": dup_count},
                "description": f"Removed {dup_count} exact duplicate rows to prevent variance distortion."
            })

        # 2. Text Standardization & Coercion
        for col in cleaned_df.columns:
            if pd.api.types.is_object_dtype(cleaned_df[col]) or pd.api.types.is_string_dtype(cleaned_df[col]):
                # Strip whitespace and collapse double spaces
                cleaned_df[col] = cleaned_df[col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
                # Replace string representations of nulls
                cleaned_df[col] = cleaned_df[col].replace(["nan", "NaN", "null", "None", "NULL", "N/A", "NA", "none", ""], np.nan)

                # Try numeric coercion if currency or percent
                non_null_s = cleaned_df[col].dropna()
                if len(non_null_s) > 0:
                    stripped = non_null_s.str.replace(r"[\$€£₹%]", "", regex=True).str.replace(",", "")
                    num_try = pd.to_numeric(stripped, errors="coerce")
                    if num_try.notnull().mean() > 0.85:
                        before_type = str(cleaned_df[col].dtype)
                        cleaned_df[col] = pd.to_numeric(cleaned_df[col].astype(str).str.replace(r"[\$€£₹%]", "", regex=True).str.replace(",", ""), errors="coerce")
                        lineage.append({
                            "step_name": f"Type Coercion: {col}",
                            "column": col,
                            "action_type": "type_coercion",
                            "before_stats": {"dtype": before_type},
                            "after_stats": {"dtype": str(cleaned_df[col].dtype)},
                            "description": f"Coerced string column '{col}' with formatted currency/numeric symbols into real numeric dtype."
                        })
                    else:
                        # Try datetime coercion
                        try:
                            dt_try = pd.to_datetime(non_null_s.head(50), errors="coerce", format="mixed")
                            if dt_try.notnull().mean() > 0.8:
                                cleaned_df[col] = pd.to_datetime(cleaned_df[col], errors="coerce", format="mixed")
                                lineage.append({
                                    "step_name": f"Datetime Parse: {col}",
                                    "column": col,
                                    "action_type": "type_coercion",
                                    "before_stats": {"dtype": "object"},
                                    "after_stats": {"dtype": "datetime64[ns]"},
                                    "description": f"Parsed string column '{col}' into ISO-compliant datetime."
                                })
                        # amazonq-ignore-next-line
                        except Exception:
                            pass

        # 3. Missing Value Handling
        cols_to_drop = []
        for col in cleaned_df.columns:
            null_count = int(cleaned_df[col].isnull().sum())
            null_pct = (null_count / len(cleaned_df)) if len(cleaned_df) > 0 else 0

            # Drop columns with >85% missing values
            if null_pct > 0.85 and len(cleaned_df) > 20:
                cols_to_drop.append(col)
                lineage.append({
                    "step_name": f"Drop Sparse Column: {col}",
                    "column": col,
                    "action_type": "drop_column",
                    "before_stats": {"null_percentage": round(null_pct * 100, 2)},
                    "after_stats": {"dropped": True},
                    "description": f"Dropped column '{col}' due to excessive missingness ({round(null_pct * 100, 1)}% nulls)."
                })
            elif null_count > 0:
                # Impute numeric with median
                if pd.api.types.is_numeric_dtype(cleaned_df[col]):
                    med_val = float(cleaned_df[col].median()) if not pd.isna(cleaned_df[col].median()) else 0.0
                    cleaned_df[col] = cleaned_df[col].fillna(med_val)
                    lineage.append({
                        "step_name": f"Median Imputation: {col}",
                        "column": col,
                        "action_type": "missing_impute",
                        "before_stats": {"null_count": null_count},
                        "after_stats": {"imputed_value": med_val, "null_count": 0},
                        "description": f"Imputed {null_count} nulls in numeric column '{col}' using robust median ({round(med_val, 2)})."
                    })
                # Impute categorical with mode or 'Unknown'
                else:
                    mode_series = cleaned_df[col].dropna().mode()
                    fill_val = str(mode_series[0]) if not mode_series.empty else "Unknown"
                    cleaned_df[col] = cleaned_df[col].fillna(fill_val)
                    lineage.append({
                        "step_name": f"Mode Imputation: {col}",
                        "column": col,
                        "action_type": "missing_impute",
                        "before_stats": {"null_count": null_count},
                        "after_stats": {"imputed_value": fill_val, "null_count": 0},
                        "description": f"Imputed {null_count} nulls in categorical column '{col}' using dominant mode ('{fill_val}')."
                    })

        if cols_to_drop:
            cleaned_df = cleaned_df.drop(columns=cols_to_drop)

        # 4. Outlier Capping (Winsorization) for numeric columns with extreme outliers
        # Pre-detect roles to build the winsorization skip-set without a second full pass
        _pre_meta = AutomatedDataCleaner.detect_column_types_and_roles(cleaned_df)
        _skip_winsor = {
            cm["name"] for cm in _pre_meta
            if cm["semantic_role"] in ("identifier", "binary") or cm["physical_type"] == "boolean"
        }

        _winsorized_cols: set = set()
        for col in cleaned_df.columns:
            if col in _skip_winsor:
                continue
            if pd.api.types.is_numeric_dtype(cleaned_df[col]) and not pd.api.types.is_bool_dtype(cleaned_df[col]):
                series = cleaned_df[col]
                q25 = series.quantile(0.25)
                q75 = series.quantile(0.75)
                iqr = q75 - q25
                if iqr > 0:
                    lower_bound = q25 - 3.0 * iqr
                    upper_bound = q75 + 3.0 * iqr
                    extreme_count = int(((series < lower_bound) | (series > upper_bound)).sum())
                    if extreme_count > 0 and (extreme_count / len(series)) < 0.05:
                        cleaned_df[col] = series.clip(lower=lower_bound, upper=upper_bound)
                        _winsorized_cols.add(col)
                        lineage.append({
                            "step_name": f"Outlier Winsorization: {col}",
                            "column": col,
                            "action_type": "outlier_treatment",
                            "before_stats": {"outlier_count": extreme_count},
                            "after_stats": {"clipped_lower": float(lower_bound), "clipped_upper": float(upper_bound)},
                            "description": f"Capped {extreme_count} extreme statistical outliers in '{col}' at 3x IQR bounds."
                        })

        # Only re-run detection if winsorization changed numeric distributions; otherwise reuse
        if _winsorized_cols:
            columns_meta = AutomatedDataCleaner.detect_column_types_and_roles(cleaned_df)
        else:
            columns_meta = _pre_meta
        quality_score = AutomatedDataCleaner.calculate_quality_score(cleaned_df, columns_meta)

        logger.info(f"Cleaning complete: {len(cleaned_df)} rows, {len(cleaned_df.columns)} cols. {len(lineage)} cleaning steps performed.")
        return cleaned_df, lineage, columns_meta, quality_score
