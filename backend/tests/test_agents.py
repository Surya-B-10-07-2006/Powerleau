import pandas as pd
import numpy as np
from backend.evidence.engine import EvidenceEngine
from backend.processing.cleaner import AutomatedDataCleaner
from backend.agents.data_analyst.agent import DataAnalystAgent
from backend.agents.data_science.agent import DataScienceAgent

def test_dual_agents_execution():
    np.random.seed(42)
    n = 100
    df = pd.DataFrame({
        "User_ID": range(n),
        "Monthly_Fee": np.random.uniform(20.0, 100.0, size=n),
        "Total_Hours": np.random.uniform(5.0, 50.0, size=n),
        "Plan_Type": np.random.choice(["Basic", "Pro", "Enterprise"], size=n),
        "Churn": np.random.choice([0, 1], size=n, p=[0.75, 0.25])
    })

    cleaned_df, lineage, columns_meta, quality_score = AutomatedDataCleaner.clean_dataset(df)
    evidence_engine = EvidenceEngine()

    # Data Analyst
    analyst_agent = DataAnalystAgent(cleaned_df, columns_meta, evidence_engine)
    analyst_res = analyst_agent.execute()
    assert analyst_res.status == "completed"
    assert len(analyst_res.kpi_cards) > 0
    assert len(analyst_res.visualizations) >= 6
    assert len({(item["chart_type"], item["title"]) for item in analyst_res.visualizations}) == len(analyst_res.visualizations)
    assert all(item["source_columns"] and item["validation_status"] == "verified" and item["evidence_id"] for item in analyst_res.visualizations)
    assert len(analyst_res.analysis_evidence) >= len(analyst_res.all_distributions)
    assert all(item["source_columns"] is not None and item["calculation"] and item["validation"] and item["evidence_id"] for item in analyst_res.analysis_evidence)

    # Data Science
    ds_agent = DataScienceAgent(cleaned_df, columns_meta, evidence_engine)
    ds_res = ds_agent.execute()
    assert ds_res.status == "completed"
    assert ds_res.problem_type in ["Classification", "Regression", "Clustering"]
    assert len(ds_res.model_benchmarks) > 0
    assert any(any(key.startswith("cv_") for key in benchmark.metrics) for benchmark in ds_res.model_benchmarks)
    assert len(ds_res.visualizations) >= 3
    assert ds_res.dataset_understanding["rows"] == n
    assert ds_res.model_limitations
    assert all(item["source_columns"] and item["validation_status"] == "verified" and item["evidence_id"] for item in ds_res.visualizations)
    assert len(ds_res.analysis_evidence) >= len(ds_res.model_benchmarks)
    assert all(item["calculation"] and item["validation"] and item["evidence_id"] for item in ds_res.analysis_evidence)
    assert len(evidence_engine.registry) > 0
