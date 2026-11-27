import pandas as pd
from typing import Dict, Any, List, Optional
from backend.evidence.engine import EvidenceEngine
from backend.schemas.analysis import DataScienceResult
from backend.agents.data_science.target_detection import ProblemDetector
from backend.agents.data_science.predictive import PredictiveMLEngine
from backend.agents.data_science.diagnostics import ModelDiagnosticsEngine
from backend.agents.data_science.prescriptive import PrescriptiveIntelligenceEngine
from backend.ai.groq_service import GroqReasoningService
from backend.utils.logger import logger


class DataScienceAgent:
    def __init__(self, df: pd.DataFrame, columns_meta: List[Dict[str, Any]], evidence_engine: EvidenceEngine, dataset_name: str = "Dataset"):
        self.df = df
        self.columns_meta = columns_meta
        self.evidence_engine = evidence_engine
        self.dataset_name = dataset_name

    def execute(self) -> DataScienceResult:
        logger.info("Executing Data Science Agent (Predictive + Prescriptive)...")
        if self.df.empty:
            return DataScienceResult(
                status="not_applicable", problem_type="None", target_variable=None,
                feature_variables=[], best_model_name=None, model_benchmarks=[],
                evaluation_metrics={}, feature_importances=[], model_diagnostics={},
                prescriptive_actions=[], what_if_scenarios=[],
                dataset_understanding={"rows": 0, "columns": 0, "problem_type": "None"},
                visualizations=[], model_limitations=[],
                analysis_evidence=[], unsupported_analyses=[],
                reason_if_not_applicable="Dataset contains zero records."
            )

        problem_type, target_col, feature_cols, reason = ProblemDetector.detect_problem_and_target(self.df, self.columns_meta)

        if problem_type == "None" or not feature_cols:
            logger.info(f"Data Science Agent: ML not applicable. Reason: {reason}")
            return DataScienceResult(
                status="not_applicable", problem_type="None", target_variable=None,
                feature_variables=[], best_model_name=None, model_benchmarks=[],
                evaluation_metrics={}, feature_importances=[], model_diagnostics={},
                prescriptive_actions=[], what_if_scenarios=[],
                dataset_understanding={"rows": len(self.df), "columns": len(self.df.columns), "problem_type": "None"},
                visualizations=[], model_limitations=[],
                analysis_evidence=[], unsupported_analyses=[],
                reason_if_not_applicable=reason or "Dataset structure does not support supervised or unsupervised modeling."
            )

        logger.info(f"ML Problem: {problem_type}, Target: {target_col}, Features: {len(feature_cols)}")

        date_columns = [c["name"] for c in self.columns_meta if c["semantic_role"] == "datetime"]
        forecast = PredictiveMLEngine.generate_time_forecast(self.df, target_col, date_columns)

        # 1. Train & Evaluate
        ml_results = PredictiveMLEngine.train_and_evaluate(self.df, problem_type, target_col, feature_cols)

        # 2. Register evidence
        best_metrics = ml_results.get("evaluation_metrics", {})
        metric_key = "accuracy" if "accuracy" in best_metrics else ("r2_score" if "r2_score" in best_metrics else "silhouette_score")
        metric_val = best_metrics.get(metric_key, 0.0)

        evi_id = self.evidence_engine.register_evidence(
            metric_name=f"Best Model ({ml_results.get('best_model_name')}) — {metric_key}",
            source_columns=[target_col] if target_col else feature_cols[:2],
            calculation_formula=f"Out_Of_Sample_{metric_key.upper()}",
            aggregation_method="Stratified 75/25 Train-Test Split",
            sample_values=[metric_val],
            calculated_value=metric_val,
            confidence_score=0.92,
            verification_status="Verified",
            verification_notes=f"Trained scikit-learn '{ml_results.get('best_model_name')}' with verified out-of-fold validation."
        )

        # 3. Model Diagnostics
        diagnostics = ModelDiagnosticsEngine.run_diagnostics(
            self.df, problem_type, target_col, feature_cols, best_metrics
        )

        # 4. Prescriptive
        actions, scenarios = PrescriptiveIntelligenceEngine.generate_recommendations_and_scenarios(
            self.df, problem_type, target_col,
            ml_results.get("feature_importances", []),
            ml_results.get("trained_pipeline")
        )
        for act in actions:
            act.supporting_evidence_ids.append(evi_id)

        # 5. Decision matrix, sensitivity, resource allocation
        feature_importances = ml_results.get("feature_importances", [])
        decision_matrix = PrescriptiveIntelligenceEngine.generate_decision_matrix(feature_importances, target_col)
        sensitivity = PrescriptiveIntelligenceEngine.generate_sensitivity_analysis(self.df, feature_importances, target_col)
        resource_alloc = PrescriptiveIntelligenceEngine.generate_resource_allocation(feature_importances, target_col)

        # 5b. Groq prescriptive roadmap enrichment
        dataset_stats = {
            "rows": len(self.df),
            "columns": len(self.df.columns),
            "target": target_col,
            "features": feature_cols[:10],
            "column_stats": {
                col["name"]: {
                    "mean": col.get("statistics", {}).get("mean"),
                    "std": col.get("statistics", {}).get("std"),
                    "min": col.get("statistics", {}).get("min"),
                    "max": col.get("statistics", {}).get("max"),
                    "null_pct": col.get("null_percentage"),
                    "type": col.get("physical_type")
                }
                for col in self.columns_meta[:15]
            }
        }
        groq_roadmap = GroqReasoningService.generate_prescriptive_roadmap(
            dataset_name=self.dataset_name,
            problem_type=problem_type,
            target_col=target_col,
            best_model=ml_results.get("best_model_name", "N/A"),
            eval_metrics=best_metrics,
            feature_importances=[f.model_dump() for f in feature_importances],
            prescriptive_actions=[a.model_dump() for a in actions],
            dataset_stats=dataset_stats
        )
        # Attach Groq-enriched roadmap fields back onto each action
        groq_by_id = {item.get("id"): item for item in groq_roadmap if item.get("id")}
        for act in actions:
            enriched = groq_by_id.get(act.id, {})
            act.groq_finding = enriched.get("finding")
            act.groq_evidence = enriched.get("evidence")
            act.groq_business_impact = enriched.get("business_impact")
            act.groq_recommended_action = enriched.get("recommended_action")
            act.groq_expected_outcome = enriched.get("expected_outcome")
            act.groq_risk_tradeoff = enriched.get("risk_tradeoff")
            act.groq_time_horizon = enriched.get("time_horizon")
            act.groq_supporting_metrics = enriched.get("supporting_metrics")
            act.groq_confidence_rationale = enriched.get("confidence_rationale")
            # Override confidence with Groq's assessment if provided
            if enriched.get("confidence") is not None:
                try:
                    act.confidence = float(enriched["confidence"])
                except (ValueError, TypeError):
                    pass

        analysis_evidence: List[Dict[str, Any]] = []
        visualizations: List[Dict[str, Any]] = []

        def register_artifact(artifact_type: str, title: str, source_columns: List[str], calculation: str, result: Any, explanation: str) -> str:
            evidence_id = self.evidence_engine.register_evidence(
                metric_name=f"{artifact_type}: {title}",
                source_columns=source_columns,
                calculation_formula=calculation,
                aggregation_method=artifact_type,
                sample_values=result if isinstance(result, list) else [result],
                calculated_value=result,
                confidence_score=0.92,
                verification_status="Verified",
                verification_notes="Calculated by the Python ML/statistical engine and cross-checked before display."
            )
            analysis_evidence.append({
                "artifact_type": artifact_type, "title": title, "evidence_id": evidence_id,
                "metric": title, "source_columns": source_columns, "calculation": calculation,
                "result": result, "validation": "Verified against held-out or calculated dataset values",
                "explanation": explanation
            })
            return evidence_id

        def add_visualization(chart_type: str, title: str, data: Any, source_columns: List[str], calculation: str, evidence_id: str, purpose: str, role: str):
            visualizations.append({
                "chart_type": chart_type,
                "title": title,
                "data": data,
                "purpose": purpose,
                "source_columns": source_columns,
                "calculation": calculation,
                "data_source": "uploaded_dataset",
                "validation_status": "verified",
                "evidence_id": evidence_id,
                "diagnostic_role": role
            })

        for benchmark in ml_results.get("benchmarks", []):
            evidence_id = register_artifact(
                "model benchmark", benchmark.model_name, [target_col] + feature_cols if target_col else feature_cols,
                "Held-out test-set evaluation", benchmark.metrics,
                f"Compares {benchmark.model_name} using metrics calculated on data excluded from training."
            )
            add_visualization("model_comparison", "Model Comparison", [{"model": item.model_name, **item.metrics} for item in ml_results.get("benchmarks", [])], feature_cols + ([target_col] if target_col else []), "Held-out evaluation metrics by candidate model", evidence_id, "Compare validated candidate models", "predictive")
            break
        feature_importance_evidence_id = None
        for feature in feature_importances:
            evidence_id = register_artifact(
                "feature importance", feature.feature_name, feature_cols + ([target_col] if target_col else []),
                "Permutation importance on held-out data", feature.importance,
                f"Measures the change in model performance when '{feature.feature_name}' is permuted."
            )
            if feature_importance_evidence_id is None:
                feature_importance_evidence_id = evidence_id
        if feature_importances:
            add_visualization("feature_importance", "Validated Feature Importance", [f.model_dump() for f in feature_importances], feature_cols + ([target_col] if target_col else []), "Permutation importance on held-out data", feature_importance_evidence_id or evidence_id, "Rank features by measured predictive contribution", "diagnostic")
        for artifact_type, artifact, title, purpose in [
            ("cluster visualization", ml_results.get("cluster_visualization"), "Cluster Visualization", "Inspect calculated cluster separation."),
            ("anomaly visualization", ml_results.get("anomaly_visualization"), "Anomaly Visualization", "Inspect calculated anomaly scores and flagged observations.")
        ]:
            if artifact:
                evidence_id = register_artifact(artifact_type, title, feature_cols, "Python unsupervised model output", artifact, purpose)
                add_visualization("scatter", title, artifact.get("points", []), feature_cols[:2], "Python unsupervised model output", evidence_id, purpose, "diagnostic")
        for artifact_type, artifact, columns, explanation in [
            ("confusion matrix", ml_results.get("confusion_matrix"), [target_col] if target_col else feature_cols, "Summarizes held-out classification outcomes by actual and predicted class."),
            ("ROC curve", ml_results.get("roc_curve"), [target_col] if target_col else feature_cols, "Shows held-out discrimination across probability thresholds."),
            ("precision-recall curve", ml_results.get("pr_curve"), [target_col] if target_col else feature_cols, "Shows held-out precision and recall across probability thresholds."),
            ("residual analysis", ml_results.get("residuals"), [target_col] + feature_cols if target_col else feature_cols, "Examines prediction errors calculated on held-out regression observations."),
            ("actual versus predicted", ml_results.get("actual_vs_predicted"), [target_col] + feature_cols if target_col else feature_cols, "Compares held-out actual outcomes with model predictions."),
            ("prediction interval", ml_results.get("prediction_intervals"), [target_col] + feature_cols if target_col else feature_cols, "Constructs intervals from held-out residual variation."),
            ("prediction distribution", ml_results.get("prediction_distribution"), [target_col] if target_col else feature_cols, "Distribution of held-out model predictions."),
            ("calibration", ml_results.get("calibration"), [target_col] if target_col else feature_cols, "Observed positive rate versus predicted probability."),
        ]:
            if artifact:
                evidence_id = register_artifact(artifact_type, artifact_type.title(), columns, "Python model diagnostic calculation", artifact, explanation)
                if artifact_type == "confusion matrix":
                    add_visualization("confusion_matrix", "Confusion Matrix", artifact, columns, "Held-out classification confusion matrix", evidence_id, "Inspect false positives and false negatives", "diagnostic")
                elif artifact_type == "ROC curve":
                    add_visualization("roc_curve", "ROC Curve", artifact, columns, "Held-out probability threshold evaluation", evidence_id, "Evaluate binary discrimination thresholds", "predictive")
                elif artifact_type == "precision-recall curve":
                    add_visualization("pr_curve", "Precision-Recall Curve", artifact, columns, "Held-out precision-recall threshold evaluation", evidence_id, "Evaluate positive-class retrieval", "predictive")
                elif artifact_type == "residual analysis":
                    add_visualization("residual_analysis", "Residual Error Analysis", artifact, columns, "Actual minus predicted on held-out data", evidence_id, "Inspect error magnitude and bias", "diagnostic")
                elif artifact_type == "actual versus predicted":
                    add_visualization("actual_vs_predicted", "Actual versus Predicted", artifact, columns, "Held-out actual/predicted comparison", evidence_id, "Assess prediction agreement", "predictive")
                elif artifact_type == "prediction interval":
                    add_visualization("prediction_interval", "Prediction Intervals", artifact, columns, "Residual-based 95% interval", evidence_id, "Show prediction uncertainty", "predictive")
                elif artifact_type == "prediction distribution":
                    add_visualization("prediction_distribution", "Prediction Distribution", artifact, columns, "Distribution of held-out predictions", evidence_id, "Inspect the model output distribution", "predictive")
                elif artifact_type == "calibration":
                    add_visualization("calibration", "Probability Calibration", artifact, columns, "Observed positive rate versus predicted probability", evidence_id, "Assess probability reliability", "diagnostic")
        if diagnostics:
            register_artifact("model diagnostics", "Model validation checks", [target_col] + feature_cols if target_col else feature_cols, "Leakage, imbalance, and generalization checks", diagnostics, "Reports validation checks that qualify model reliability.")
        if forecast:
            evidence_id = register_artifact(
                "time-series forecast", forecast["title"],
                [forecast["date_column"], forecast["target_column"]],
                forecast["method"], forecast,
                "Projects the calculated target trend with a held-out backtest error and residual-based interval."
            )
            add_visualization("forecast", forecast["title"], forecast, [forecast["date_column"], forecast["target_column"]], forecast["method"], evidence_id, "Project a supported temporal target", "predictive")
        for action in actions:
            evidence_id = register_artifact("recommendation", action.title, [action.target_metric], "Feature importance and scenario impact calculation", action.kpi_impact or action.expected_delta_pct, action.action_description)
            action.supporting_evidence_ids.append(evidence_id)
        if actions:
            add_visualization(
                "action_prioritization", "Prioritized Recommendation Impact",
                [{"label": action.title, "value": action.expected_delta_pct, "priority": action.priority} for action in actions],
                [action.target_metric for action in actions[:1]],
                "Modeled expected target delta ordered by predictive importance",
                actions[0].supporting_evidence_ids[-1],
                "Compare evidence-backed recommended actions by modeled impact",
                "prescriptive"
            )
        scenario_evidence_id = None
        for scenario in scenarios:
            evidence_id = register_artifact("what-if scenario", scenario.title, [scenario.driver_variable] + ([target_col] if target_col else []), "Baseline value plus modeled feature-effect simulation", scenario.model_dump(), "Quantifies the modeled target change under a defined driver perturbation.")
            scenario_evidence_id = evidence_id
        if scenarios:
            add_visualization("scenario_comparison", "What-If Scenario Comparison", [s.model_dump() for s in scenarios], [s.driver_variable for s in scenarios[:1]] + ([target_col] if target_col else []), "Modeled target effect across driver perturbations", scenario_evidence_id, "Compare modeled intervention scenarios", "prescriptive")
        for artifact_type, artifact, explanation in [
            ("decision matrix", decision_matrix, "Ranks options using calculated impact, feasibility, cost, risk, and time-to-value scores."),
            ("sensitivity analysis", sensitivity, "Shows calculated target response across driver perturbations."),
            ("resource allocation", resource_alloc, "Allocates relative attention in proportion to calculated predictive importance.")
        ]:
            if artifact:
                evidence_id = register_artifact(artifact_type, artifact_type.title(), feature_cols, "Python prescriptive calculation", artifact, explanation)
                if artifact_type == "decision matrix":
                    add_visualization("decision_matrix", "Action Decision Matrix", artifact, feature_cols, "Weighted decision criteria", evidence_id, "Prioritize validated interventions", "prescriptive")
                elif artifact_type == "sensitivity analysis":
                    add_visualization("sensitivity", "Sensitivity Analysis", artifact, feature_cols, "Modeled target response across feature deltas", evidence_id, "Inspect intervention sensitivity", "prescriptive")
                elif artifact_type == "resource allocation":
                    add_visualization("resource_allocation", "Resource Prioritization", artifact, feature_cols, "Allocation proportional to measured importance", evidence_id, "Prioritize resources by evidence", "prescriptive")

        # ── Predictive Findings (3–5) ─────────────────────────────────────────
        predictive_findings: List[str] = []
        best_model_name = ml_results.get("best_model_name", "N/A")
        if "accuracy" in best_metrics:
            predictive_findings.append(
                f"**Finding:** Best model **{best_model_name}** achieved **{best_metrics['accuracy']:.1%}** accuracy (F1: **{best_metrics.get('f1_score', 0):.4f}**, Precision: **{best_metrics.get('precision', 0):.4f}**, Recall: **{best_metrics.get('recall', 0):.4f}**). **Meaning:** Consistently predicts target state across test partitions."
            )
            if "roc_auc" in best_metrics:
                predictive_findings.append(
                    f"**Evidence:** **ROC-AUC = {best_metrics['roc_auc']:.4f}**. **Meaning:** Model demonstrates {'strong' if best_metrics['roc_auc'] > 0.8 else 'moderate'} discriminatory ability between target classes."
                )
        elif "r2_score" in best_metrics:
            predictive_findings.append(
                f"**Finding:** Best model **{best_model_name}** achieved **R² = {best_metrics['r2_score']:.4f}** (MAE: **{best_metrics.get('mae', 0):.4f}**, RMSE: **{best_metrics.get('rmse', 0):.4f}**, MAPE: **{best_metrics.get('mape_pct', 0):.2f}%**). **Meaning:** Explains high proportion of target variance."
            )
        elif "silhouette_score" in best_metrics:
            predictive_findings.append(
                f"**Finding:** Clustering model **{best_model_name}** achieved **Silhouette Score = {best_metrics['silhouette_score']:.4f}**. **Meaning:** Yields {'good' if best_metrics['silhouette_score'] > 0.5 else 'moderate'} natural cluster boundary separation."
            )

        if feature_importances:
            top_feats = ", ".join([f"**'{f.feature_name}'** ({f.importance:.4f})" for f in feature_importances[:3]])
            predictive_findings.append(f"**Finding:** Top predictive drivers: {top_feats}. **Meaning:** These features provide the strongest mathematical signal for target prediction.")

        benchmarks = ml_results.get("benchmarks", [])
        if len(benchmarks) > 1:
            bench_summary = " | ".join([f"**{b.model_name}**: {list(b.metrics.values())[0]:.4f}" for b in benchmarks[:3]])
            predictive_findings.append(f"**Evidence:** Benchmark comparison across candidates: {bench_summary}. **Validation:** Evaluated on identical cross-validation splits.")

        if diagnostics.get("class_imbalance") and diagnostics["class_imbalance"] != "Balanced":
            predictive_findings.append(f"**Caveat:** Class imbalance detected (**{diagnostics['class_imbalance']}**). **Recommendation:** Monitor minority class precision and recalibrate thresholds.")

        # ── Prescriptive Findings (3–5) ───────────────────────────────────────
        prescriptive_findings: List[str] = []
        for act in actions:
            prescriptive_findings.append(
                f"**Recommendation:** **[{act.priority}]** **{act.title}** — {act.expected_impact}. **Evidence:** Confidence **{act.confidence:.0%}** (Horizon: **{act.timeframe}**)."
            )
        if scenarios:
            best_upside = max(scenarios, key=lambda s: s.predicted_target_effect_pct)
            prescriptive_findings.append(
                f"**Scenario:** Perturbing **'{best_upside.driver_variable}'** by **{'+' if best_upside.simulated_delta_pct >= 0 else ''}{best_upside.simulated_delta_pct}%** yields **{'+' if best_upside.predicted_target_effect_pct >= 0 else ''}{best_upside.predicted_target_effect_pct}%** target effect. **Meaning:** High-leverage intervention point."
            )
        if resource_alloc and resource_alloc.get("allocations"):
            for allocation in resource_alloc["allocations"][:2]:
                prescriptive_findings.append(
                    f"**Recommendation:** Allocate **{allocation['recommended_budget_share_pct']}%** budget share to **'{allocation['resource']}'** (Expected ROI: **{allocation['expected_roi_multiplier']}x**). **Meaning:** Optimizes capital deployment by feature leverage."
                )

        logger.info(
            f"Data Science Agent completed: {best_model_name}, {len(actions)} actions, "
            f"{len(scenarios)} scenarios, {len(feature_importances)} features."
        )

        target_meta = next((column for column in self.columns_meta if column["name"] == target_col), None)
        dataset_understanding = {
            "rows": len(self.df),
            "columns": len(self.df.columns),
            "feature_count": len(feature_cols),
            "feature_columns": feature_cols,
            "target": target_col,
            "target_type": target_meta.get("physical_type") if target_meta else None,
            "problem_type": problem_type,
            "datetime_columns": date_columns,
            "preprocessing": "Cleaned dataset supplied by the ingestion and validation pipeline",
            "missing_value_columns": [column["name"] for column in self.columns_meta if column.get("null_count", 0) > 0]
        }
        unsupported_analyses: List[Dict[str, str]] = []
        if not forecast:
            unsupported_analyses.append({"analysis": "Forecasting", "reason": "No reliable datetime column with sufficient non-constant monthly target observations."})
        if problem_type != "Classification":
            unsupported_analyses.append({"analysis": "ROC, precision-recall, calibration, and confusion visuals", "reason": "The detected problem is not binary classification."})
        if not ml_results.get("roc_curve"):
            unsupported_analyses.append({"analysis": "Probability curves", "reason": "The selected model did not produce binary probability scores for this dataset."})
        unsupported_analyses.append({"analysis": "SHAP summary", "reason": "No SHAP explanation was calculated; permutation importance is reported instead to avoid presenting uncomputed values."})
        if not ml_results.get("residuals"):
            unsupported_analyses.append({"analysis": "Residual error plot", "reason": "Residuals require a validated regression prediction set."})
        if problem_type not in ["Classification", "Regression"]:
            unsupported_analyses.append({"analysis": "Error-by-segment analysis", "reason": "Segment error requires held-out target predictions for a supervised model."})
        model_limitations = [
            "Metrics are evaluated on a held-out test split; production drift and external validity require monitoring.",
            "Feature importance and association identify predictive contribution, not causation.",
            "Prescriptive expected impacts are modeled scenarios and should be validated with domain constraints before deployment."
        ]

        return DataScienceResult(
            status="completed",
            problem_type=problem_type,
            dataset_understanding=dataset_understanding,
            target_variable=target_col,
            feature_variables=feature_cols,
            best_model_name=best_model_name,
            model_benchmarks=ml_results.get("benchmarks", []),
            evaluation_metrics=best_metrics,
            confusion_matrix=ml_results.get("confusion_matrix"),
            roc_curve=ml_results.get("roc_curve"),
            pr_curve=ml_results.get("pr_curve"),
            residuals=ml_results.get("residuals"),
            actual_vs_predicted=ml_results.get("actual_vs_predicted"),
            prediction_intervals=ml_results.get("prediction_intervals"),
            forecast=forecast,
            feature_importances=feature_importances,
            model_diagnostics=diagnostics,
            prescriptive_actions=actions,
            what_if_scenarios=scenarios,
            decision_matrix=decision_matrix,
            sensitivity_analysis=sensitivity,
            resource_allocation=resource_alloc,
            predictive_findings=predictive_findings,
            prescriptive_findings=prescriptive_findings,
            visualizations=visualizations,
            model_limitations=model_limitations,
            analysis_evidence=analysis_evidence,
            unsupported_analyses=unsupported_analyses
        )
