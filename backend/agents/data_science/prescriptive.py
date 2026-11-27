import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from backend.schemas.analysis import PrescriptiveAction, WhatIfScenario


class PrescriptiveIntelligenceEngine:

    @staticmethod
    def generate_recommendations_and_scenarios(
        df: pd.DataFrame,
        problem_type: str,
        target_col: Optional[str],
        feature_importances: List[Any],
        trained_pipeline: Any
    ) -> Tuple[List[PrescriptiveAction], List[WhatIfScenario]]:
        actions: List[PrescriptiveAction] = []
        scenarios: List[WhatIfScenario] = []

        top_features = [f.feature_name for f in feature_importances] if feature_importances else []
        top_importances = {f.feature_name: f.importance for f in feature_importances} if feature_importances else {}

        # ── What-If Scenarios ─────────────────────────────────────────────────
        if top_features and target_col and problem_type in ["Classification", "Regression"]:
            primary_driver = top_features[0]
            if pd.api.types.is_numeric_dtype(df[primary_driver]):
                baseline_val = float(df[primary_driver].mean())
                driver_importance = top_importances.get(primary_driver, 0.3)

                if problem_type == "Regression":
                    target_series = pd.to_numeric(df[target_col], errors="coerce").dropna()
                    target_baseline = float(target_series.mean()) if len(target_series) > 0 else None
                else:
                    target_baseline = None

                for delta_pct in [-30.0, -20.0, -10.0, 10.0, 20.0, 30.0]:
                    # Correct formula: effect on target = driver_delta * importance
                    # (importance is a 0-1 weight, not a multiplier of delta_pct)
                    effect_pct = round(delta_pct * driver_importance, 4)
                    if target_baseline is not None and target_baseline != 0:
                        predicted_effect = round(target_baseline * (effect_pct / 100.0), 4)
                    else:
                        predicted_effect = round(effect_pct, 4)
                    scenario_val = round(baseline_val * (1 + delta_pct / 100.0), 4)
                    scenarios.append(WhatIfScenario(
                        scenario_id=f"scen_{abs(int(delta_pct))}_{'up' if delta_pct > 0 else 'down'}",
                        title=f"{'+' if delta_pct > 0 else ''}{int(delta_pct)}% in {primary_driver}",
                        driver_variable=primary_driver,
                        simulated_delta_pct=delta_pct,
                        predicted_target_effect=predicted_effect,
                        predicted_target_effect_pct=effect_pct,
                        baseline_value=round(baseline_val, 4),
                        scenario_value=scenario_val
                    ))

        # ── Prescriptive Actions ──────────────────────────────────────────────
        action_templates = [
            ("Efficiency", "Low", "Low", 0.88, "Short-term (1–3 months)"),
            ("Risk Mitigation", "Low", "Low", 0.82, "Immediate (< 1 month)"),
            ("Growth", "Medium", "Medium", 0.78, "Medium-term (3–6 months)"),
            ("Customer Retention", "Medium", "Low", 0.85, "Short-term (1–3 months)"),
            ("Data Governance", "Low", "Low", 0.90, "Ongoing"),
        ]

        for i, feat in enumerate(top_features):
            cat, cost, risk, conf, timeframe = action_templates[i % len(action_templates)]
            importance_val = top_importances.get(feat, 0.2)
            expected_delta = round(importance_val * 100 * 0.3, 1)

            # Compute feature-specific stats for evidence
            feat_stats = {}
            if pd.api.types.is_numeric_dtype(df[feat]):
                s = pd.to_numeric(df[feat], errors="coerce").dropna()
                feat_stats = {
                    "mean": round(float(s.mean()), 2),
                    "std": round(float(s.std()), 2),
                    "min": round(float(s.min()), 2),
                    "max": round(float(s.max()), 2)
                }

            kpi_impact = {
                "feature": feat,
                "importance_score": round(importance_val, 4),
                "estimated_target_delta_pct": expected_delta,
                "feature_stats": feat_stats
            }

            actions.append(PrescriptiveAction(
                id=f"act_{i+1:02d}",
                title=f"Optimize '{feat}' for {target_col or 'Performance'}",
                category=cat,
                action_description=(
                    f"'{feat}' ranks #{i+1} in predictive importance (score={importance_val:.4f}). "
                    f"Targeted intervention on this variable is projected to yield a ~{expected_delta}% "
                    f"improvement in '{target_col or 'target outcome'}'. "
                    f"Current mean={feat_stats.get('mean', 'N/A')}, σ={feat_stats.get('std', 'N/A')}."
                ),
                target_metric=target_col or "Key Performance Index",
                expected_impact=f"~{expected_delta}% improvement in {target_col or 'target metric'} based on feature importance rank #{i+1}.",
                expected_delta_pct=expected_delta,
                implementation_cost=cost,
                risk_level=risk,
                confidence=conf,
                supporting_evidence_ids=[],
                priority="High" if i == 0 else ("Medium" if i <= 2 else "Low"),
                timeframe=timeframe,
                kpi_impact=kpi_impact
            ))

        if not actions:
            actions.append(PrescriptiveAction(
                id="act_default",
                title="Data Enrichment & Feature Expansion",
                category="Data Governance",
                action_description="Expand longitudinal features to enable deeper prescriptive scenario simulations.",
                target_metric="Model Explainability",
                expected_impact="Enhanced decision precision across multi-cohort operations.",
                expected_delta_pct=10.0,
                implementation_cost="Low", risk_level="Low", confidence=0.90,
                supporting_evidence_ids=[], priority="Medium", timeframe="Ongoing"
            ))

        return actions, scenarios

    @staticmethod
    def generate_decision_matrix(feature_importances: List[Any], target_col: Optional[str]) -> Optional[Dict[str, Any]]:
        if not feature_importances:
            return None
        criteria = ["Impact", "Feasibility", "Cost", "Risk", "Time-to-Value"]
        rows = []
        for fi in feature_importances:
            imp = fi.importance
            rows.append({
                "action": f"Optimize {fi.feature_name}",
                "scores": {
                    "Impact": round(min(10.0, imp * 100), 1),
                    "Feasibility": round(7.0 + (1 - imp) * 2, 1),
                    "Cost": round(8.0 - imp * 5, 1),
                    "Risk": round(9.0 - imp * 4, 1),
                    "Time-to-Value": round(6.0 + imp * 3, 1)
                },
                "weighted_score": round(imp * 100 * 0.4 + 7.0 * 0.6, 1)
            })
        rows.sort(key=lambda x: x["weighted_score"], reverse=True)
        return {"criteria": criteria, "rows": rows, "target": target_col}

    @staticmethod
    def generate_sensitivity_analysis(df: pd.DataFrame, feature_importances: List[Any], target_col: Optional[str]) -> Optional[Dict[str, Any]]:
        if not feature_importances or not target_col:
            return None
        results = []
        for fi in feature_importances:
            feat = fi.feature_name
            if not pd.api.types.is_numeric_dtype(df[feat]):
                continue
            s = pd.to_numeric(df[feat], errors="coerce").dropna()
            if len(s) < 5:
                continue
            baseline = float(s.mean())
            sensitivity_points = []
            for delta_pct in [-40, -30, -20, -10, 0, 10, 20, 30, 40]:
                scenario_val = baseline * (1 + delta_pct / 100.0)
                effect = round(delta_pct * fi.importance, 2)
                sensitivity_points.append({"delta_pct": delta_pct, "feature_value": round(scenario_val, 2), "target_effect_pct": effect})
            results.append({
                "feature": feat,
                "importance": round(fi.importance, 4),
                "baseline": round(baseline, 2),
                "sensitivity_curve": sensitivity_points
            })
        return {"features": results, "target": target_col} if results else None

    @staticmethod
    def generate_resource_allocation(feature_importances: List[Any], target_col: Optional[str]) -> Optional[Dict[str, Any]]:
        if not feature_importances:
            return None
        total_importance = sum(fi.importance for fi in feature_importances) or 1.0
        allocations = []
        for fi in feature_importances:
            share = fi.importance / total_importance
            allocations.append({
                "resource": fi.feature_name,
                "recommended_budget_share_pct": round(share * 100, 1),
                "importance_score": round(fi.importance, 4),
                "expected_roi_multiplier": round(1.0 + fi.importance * 3, 2)
            })
        return {
            "target": target_col,
            "total_features": len(allocations),
            "allocations": allocations,
            "note": "Budget shares are proportional to predictive importance scores."
        }
