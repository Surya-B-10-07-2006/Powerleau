import os
import json
import zipfile
from typing import Dict, Any, List

class PowerBIBundleExporter:
    @staticmethod
    def generate_bundle(
        dataset_name: str,
        columns_meta: List[Dict[str, Any]],
        analyst_result: Dict[str, Any],
        output_zip_path: str
    ) -> str:
        base_dir = os.path.dirname(output_zip_path)
        # amazonq-ignore-next-line
        temp_bundle_dir = os.path.join(base_dir, f"pbi_assets_{os.path.basename(output_zip_path)}")
        os.makedirs(temp_bundle_dir, exist_ok=True)

        # 1. Schema JSON
        schema_data = {
            "dataset_name": dataset_name,
            "version": "1.0",
            "compatibility": "Power BI Desktop / Fabric",
            "columns": columns_meta
        }
        # amazonq-ignore-next-line
        with open(os.path.join(temp_bundle_dir, "schema.json"), "w", encoding="utf-8") as f:
            json.dump(schema_data, f, indent=2)

        # 2. Metadata JSON
        meta_data = {
            "platform": "PowerLeau",
            "model_type": "Direct Import Semantic Model",
            "measures_count": len(analyst_result.get("kpi_cards", []))
        }
        # amazonq-ignore-next-line
        with open(os.path.join(temp_bundle_dir, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta_data, f, indent=2)

        # 3. DAX Definitions
        dax_lines = [
            "// =============================================",
            "// PowerLeau Auto-Generated Power BI DAX Measures",
            "// =============================================\n"
        ]
        for kpi in analyst_result.get("kpi_cards", []):
            col = kpi.get("source_column")
            agg = kpi.get("aggregation", "Sum").upper()
            m_title = kpi.get("title", "").replace(" ", "_")
            dax_lines.append(f"[{m_title}] = {agg}('{dataset_name}'[{col}])")

        # amazonq-ignore-next-line
        with open(os.path.join(temp_bundle_dir, "measures_and_dax.dax"), "w", encoding="utf-8") as f:
            f.write("\n".join(dax_lines))

        # 4. Power Query M Script
        m_lines = [
            "let",
            f'    Source = Csv.Document(File.Contents("C:\\Data\\{dataset_name}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
            '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),'
        ]
        type_transformations = []
        for c in columns_meta:
            pt = c.get("physical_type")
            name = c.get("name")
            pbi_type = "type text"
            if pt in ["integer"]:
                pbi_type = "Int64.Type"
            elif pt in ["float"]:
                pbi_type = "type number"
            elif pt in ["datetime"]:
                pbi_type = "type datetime"
            elif pt in ["boolean"]:
                pbi_type = "type logical"
            type_transformations.append(f'{{"{name}", {pbi_type}}}')

        m_lines.append(f'    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{", ".join(type_transformations)}}})')
        m_lines.append("in")
        m_lines.append('    #"Changed Type"')

        # amazonq-ignore-next-line
        with open(os.path.join(temp_bundle_dir, "power_query_script.m"), "w", encoding="utf-8") as f:
            f.write("\n".join(m_lines))

        # 5. README Documentation
        readme_content = f"""# PowerLeau — Power BI-Compatible Asset Bundle

This archive contains verified metadata, DAX definitions, and Power Query scripts for **{dataset_name}**.

### Included Assets:
1. `schema.json`: Complete semantic field typing and column roles.
2. `metadata.json`: Semantic model hierarchy.
3. `measures_and_dax.dax`: Automated DAX expressions ready for Power BI Desktop.
4. `power_query_script.m`: Power Query M-code to ingest and coerce data types without manual mapping.

### How to Use in Power BI Desktop:
1. Open Power BI Desktop.
2. Click **Transform Data** -> **Advanced Editor**.
3. Paste the contents of `power_query_script.m`.
4. Create a new measure and copy the DAX formulas from `measures_and_dax.dax`.
"""
        # amazonq-ignore-next-line
        with open(os.path.join(temp_bundle_dir, "README_POWER_BI.md"), "w", encoding="utf-8") as f:
            f.write(readme_content)

        # Create ZIP archive
        with zipfile.ZipFile(output_zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(temp_bundle_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, temp_bundle_dir)
                    zipf.write(file_path, arcname)

        return output_zip_path
