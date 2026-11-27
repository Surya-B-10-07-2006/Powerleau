import pandas as pd
from typing import Dict, Any, List

class DataFileExporter:
    @staticmethod
    def export_cleaned_csv(df: pd.DataFrame, output_path: str) -> str:
        df.to_csv(output_path, index=False)
        return output_path

    @staticmethod
    def export_excel_bundle(
        df: pd.DataFrame,
        columns_meta: List[Dict[str, Any]],
        cleaning_lineage: List[Dict[str, Any]],
        output_path: str
    ) -> str:
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            # 1. Cleaned Data
            df.to_excel(writer, sheet_name="Cleaned Data", index=False)

            # 2. Data Dictionary
            dict_df = pd.DataFrame([
                {
                    "Column Name": c.get("name"),
                    "Physical Type": c.get("physical_type"),
                    "Semantic Role": c.get("semantic_role"),
                    "Null Count": c.get("null_count"),
                    "Null Pct": f"{c.get('null_percentage')}%",
                    "Unique Values": c.get("unique_count")
                }
                for c in columns_meta
            ])
            dict_df.to_excel(writer, sheet_name="Data Dictionary", index=False)

            # 3. Cleaning Lineage
            if cleaning_lineage:
                lineage_df = pd.DataFrame([
                    {
                        "Step Name": l.get("step_name"),
                        "Column": l.get("column", "Dataset-wide"),
                        "Action Type": l.get("action_type"),
                        "Description": l.get("description")
                    }
                    for l in cleaning_lineage
                ])
                lineage_df.to_excel(writer, sheet_name="Cleaning Lineage", index=False)

        return output_path
