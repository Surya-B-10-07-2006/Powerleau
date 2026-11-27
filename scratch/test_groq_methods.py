import sys
import os
import json

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, ".")
from backend.utils.config import settings
from backend.ai.groq_service import GroqReasoningService

print("=== 1. CHECK CONFIGURATION ===")
print(f"settings.GROQ_MODEL: {settings.GROQ_MODEL}")
print(f"GroqReasoningService.get_model(): {GroqReasoningService.get_model()}")
assert GroqReasoningService.get_model() == "openai/gpt-oss-120b", "Expected openai/gpt-oss-120b model!"
print("Model check PASSED.")

print("\n=== 2. TEST VALIDATE CONFIGURATION ===")
val_result = GroqReasoningService.validate_configuration()
print(f"Validation result: {val_result}")
assert val_result.get("status") == "validated", f"Validation status not 'validated': {val_result}"
print("Startup validation check PASSED.")

print("\n=== 3. TEST GENERATE_NARRATIVE ===")
narrative = GroqReasoningService.generate_narrative(
    dataset_name="Sales_Q3_Performance.csv",
    analyst_summary="Sales increased 12% quarter over quarter.",
    kpis=[
        {"title": "Revenue", "formatted_value": "$1,250,000", "min_value": 500, "max_value": 50000, "std_dev": 2100},
        {"title": "Units Sold", "formatted_value": "4,200", "min_value": 1, "max_value": 50, "std_dev": 5.4}
    ],
    drivers=[
        {"driver_name": "discount_rate", "variance_explained_pct": 34.2, "target_metric": "Revenue", "direction": "positive"}
    ],
    ml_result={
        "problem_type": "Regression",
        "best_model_name": "GradientBoostingRegressor",
        "evaluation_metrics": {"r2": 0.88, "rmse": 124.5},
        "feature_importances": [
            {"feature_name": "discount_rate", "importance": 0.42},
            {"feature_name": "region_North", "importance": 0.28}
        ],
        "prescriptive_actions": [
            {"id": "act_1", "title": "Optimize Discount Rates"}
        ]
    }
)
print("Narrative output keys:", list(narrative.keys()))
print("Executive Headline:", narrative.get("executive_headline"))
assert "executive_headline" in narrative, "Missing executive_headline"
print("Generate Narrative PASSED.")

print("\n=== 4. TEST GENERATE_PRESCRIPTIVE_ROADMAP ===")
roadmap = GroqReasoningService.generate_prescriptive_roadmap(
    dataset_name="Sales_Q3_Performance.csv",
    problem_type="Regression",
    target_col="Revenue",
    best_model="GradientBoostingRegressor",
    eval_metrics={"r2": 0.88, "rmse": 124.5},
    feature_importances=[
        {"feature_name": "discount_rate", "importance": 0.42},
        {"feature_name": "region_North", "importance": 0.28}
    ],
    prescriptive_actions=[
        {
            "id": "act_1",
            "title": "Optimize Discount Rate Strategy",
            "category": "Pricing & Margins",
            "action_description": "Standardize promotional discount caps at 15%",
            "expected_delta_pct": 8.5,
            "priority": "High",
            "timeframe": "Near-term (30–60 days)",
            "kpi_impact": {
                "feature": "discount_rate",
                "importance_score": 0.42,
                "feature_stats": {"mean": 0.12, "std": 0.05, "min": 0.0, "max": 0.35}
            }
        }
    ],
    dataset_stats={
        "rows": 4200,
        "columns": 8,
        "numeric_columns": ["Revenue", "Units Sold", "discount_rate"]
    }
)
print(f"Roadmap items count: {len(roadmap)}")
if roadmap:
    item = roadmap[0]
    print("Roadmap item 0 keys:", list(item.keys()))
    print("Finding:", item.get("finding"))
    print("Business Impact:", item.get("business_impact"))
    print("Recommended Action:", item.get("recommended_action"))
assert len(roadmap) > 0, "Roadmap returned empty list"
print("Generate Prescriptive Roadmap PASSED.")

print("\n=== 5. TEST ANSWER_DATASET_QA ===")
qa_ans = GroqReasoningService.answer_dataset_qa(
    run_id="run_test_123",
    user_question="What is the top driver for Revenue in this dataset?",
    dataset_name="Sales_Q3_Performance.csv",
    dataset_stats={"rows": 4200, "columns": 8, "numeric_columns": ["Revenue", "discount_rate"]},
    ml_result={
        "problem_type": "Regression",
        "best_model_name": "GradientBoostingRegressor",
        "evaluation_metrics": {"r2": 0.88},
        "feature_importances": [{"feature_name": "discount_rate", "importance": 0.42}],
        "prescriptive_actions": [{"title": "Optimize Discount Rate Strategy"}]
    },
    analyst_result={
        "kpi_cards": [{"title": "Revenue", "formatted_value": "$1,250,000"}],
        "diagnostic_drivers": [{"driver_name": "discount_rate", "variance_explained_pct": 34.2, "target_metric": "Revenue", "direction": "positive"}]
    },
    python_answer={"query": "top driver", "answer": "discount_rate explains 34.2% variance"},
    conversation_history=[]
)
print("QA Answer:")
print(qa_ans)
assert len(qa_ans) > 20, "QA answer too short"
print("Answer Dataset QA PASSED.")

print("\n==========================================")
print("ALL GROQ METHODS WITH openai/gpt-oss-120b TESTED SUCCESSFULLY!")
print("==========================================")
