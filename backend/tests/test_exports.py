import os
import tempfile
import pandas as pd
from pptx import Presentation
from backend.exports.pdf_exporter import PDFReportExporter
from backend.exports.pptx_exporter import PPTXReportExporter
from backend.exports.csv_xlsx_exporter import DataFileExporter
from backend.exports.powerbi_bundle import PowerBIBundleExporter

def test_all_exports():
    temp_dir = tempfile.mkdtemp()
    
    mock_run = {
        "id": "run_test_123",
        "result": {
            "dataset_name": "Test_Dataset.csv",
            "narrative": {
                "executive_headline": "Test executive summary headline.",
                "operational_overview": "Operational metrics look stable.",
                "diagnostic_explanation": "Variance explained by key segment.",
                "strategic_outlook": "Prioritize operational retention."
            },
            "data_analyst": {
                "executive_summary": "Summary of what happened.",
                "kpi_cards": [
                    {
                        "id": "kpi_1",
                        "title": "Sum Revenue",
                        "formatted_value": "$125,400.00",
                        "aggregation": "Sum",
                        "source_column": "Revenue",
                        "evidence_id": "evi_1"
                    }
                ],
                "diagnostic_drivers": [
                    {
                        "driver_name": "Region",
                        "target_metric": "Revenue",
                        "variance_explained_pct": 34.5,
                        "direction": "Positive"
                    }
                ],
                "descriptive_findings": ["Revenue is verified across three records."],
                "diagnostic_findings": ["Region is an associated driver."],
                "visualizations": [
                    {
                        "chart_type": "bar",
                        "title": "Revenue by Region",
                        "data": [{"category": "North", "value": 800}, {"category": "South", "value": 400}],
                        "source_columns": ["Region", "Revenue"],
                        "purpose": "Compare regional revenue contribution",
                        "validation_status": "verified",
                        "evidence_id": "evi_1"
                    }
                ]
            },
            "data_science": {
                "problem_type": "Classification",
                "best_model_name": "Random Forest",
                "evaluation_metrics": {"accuracy": 0.89, "f1_score": 0.88},
                "predictive_findings": ["Random Forest accuracy is 89%."],
                "prescriptive_findings": ["Prioritize high-risk accounts."],
                "visualizations": [
                    {
                        "chart_type": "model_comparison",
                        "title": "Model Comparison",
                        "data": [{"model": "Random Forest", "accuracy": 0.89}, {"model": "Logistic Regression", "accuracy": 0.84}],
                        "source_columns": ["features", "target"],
                        "purpose": "Compare validated models",
                        "validation_status": "verified",
                        "evidence_id": "evi_2"
                    }
                ],
                "prescriptive_actions": [
                    {
                        "title": "Mitigate Customer Churn",
                        "category": "Retention",
                        "action_description": "Intervene on high-risk accounts.",
                        "expected_impact": "12% reduction in churn",
                        "implementation_cost": "Low",
                        "risk_level": "Low"
                    }
                ]
            }
        }
    }

    df = pd.DataFrame({"ID": [1, 2, 3], "Revenue": [100, 200, 300]})
    cols_meta = [
        {"name": "ID", "physical_type": "integer", "semantic_role": "identifier", "null_count": 0, "null_percentage": 0.0, "unique_count": 3},
        {"name": "Revenue", "physical_type": "float", "semantic_role": "monetary", "null_count": 0, "null_percentage": 0.0, "unique_count": 3}
    ]

    # 1. PDF
    pdf_path = os.path.join(temp_dir, "test_report.pdf")
    PDFReportExporter.generate_report(mock_run, pdf_path)
    assert os.path.exists(pdf_path)
    assert os.path.getsize(pdf_path) > 1000

    # 2. PPTX
    pptx_path = os.path.join(temp_dir, "test_presentation.pptx")
    PPTXReportExporter.generate_presentation(mock_run, pptx_path)
    assert os.path.exists(pptx_path)
    assert os.path.getsize(pptx_path) > 1000
    assert len(Presentation(pptx_path).slides) >= 8

    # 3. Cleaned CSV
    csv_path = os.path.join(temp_dir, "test_cleaned.csv")
    DataFileExporter.export_cleaned_csv(df, csv_path)
    assert os.path.exists(csv_path)

    # 4. Cleaned XLSX
    xlsx_path = os.path.join(temp_dir, "test_bundle.xlsx")
    DataFileExporter.export_excel_bundle(df, cols_meta, [], xlsx_path)
    assert os.path.exists(xlsx_path)

    # 5. Power BI Bundle ZIP
    pbi_path = os.path.join(temp_dir, "test_powerbi.zip")
    PowerBIBundleExporter.generate_bundle("Test_Dataset.csv", cols_meta, mock_run["result"]["data_analyst"], pbi_path)
    assert os.path.exists(pbi_path)
    assert os.path.getsize(pbi_path) > 200
