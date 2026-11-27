import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Any, List, Optional
from backend.evidence.engine import EvidenceEngine
from backend.schemas.analysis import CorrelationEntry, DiagnosticDriver


class DiagnosticAnalyticsEngine:

    @staticmethod
    def calculate_correlations(df: pd.DataFrame, columns_meta: List[Dict[str, Any]], evidence_engine: EvidenceEngine) -> List[CorrelationEntry]:
        correlations: List[CorrelationEntry] = []
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if len(num_cols) < 2:
            return []

        for i in range(len(num_cols)):
            for j in range(i + 1, len(num_cols)):
                col_a, col_b = num_cols[i], num_cols[j]
                sub = df[[col_a, col_b]].apply(pd.to_numeric, errors="coerce").dropna()
                if len(sub) < 5:
                    continue
                try:
                    r, p_val = stats.pearsonr(sub[col_a], sub[col_b])
                    if np.isnan(r):
                        continue
                    abs_r = abs(r)
                    if abs_r >= 0.7:
                        strength = "Strong Positive" if r > 0 else "Strong Negative"
                    elif abs_r >= 0.4:
                        strength = "Moderate Positive" if r > 0 else "Moderate Negative"
                    elif abs_r >= 0.2:
                        strength = "Weak Positive" if r > 0 else "Weak Negative"
                    else:
                        strength = "Negligible"

                    evi_id = evidence_engine.register_evidence(
                        metric_name=f"Correlation({col_a}, {col_b})",
                        source_columns=[col_a, col_b],
                        calculation_formula=f"Pearson_r({col_a}, {col_b})",
                        aggregation_method="Pearson Correlation",
                        sample_values=sub[col_a].head(5).tolist(),
                        calculated_value=float(r),
                        confidence_score=0.95 if p_val < 0.05 else 0.7,
                        verification_status="Verified",
                        verification_notes=f"n={len(sub)}, p={p_val:.4e}"
                    )
                    correlations.append(CorrelationEntry(
                        feature_a=col_a, feature_b=col_b,
                        coefficient=round(float(r), 3), method="pearson",
                        p_value=round(float(p_val), 5), strength=strength,
                        evidence_id=evi_id
                    ))
                except Exception:
                    continue

        correlations.sort(key=lambda x: abs(x.coefficient), reverse=True)
        return correlations

    @staticmethod
    def build_correlation_matrix(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if len(num_cols) < 3:
            return None
        try:
            sub = df[num_cols].apply(pd.to_numeric, errors="coerce").dropna()
            if len(sub) < 5:
                return None
            corr = sub.corr().round(3)
            cells = [{"row": r, "col": c, "value": round(float(corr.loc[r, c]), 3)}
                     for r in corr.index for c in corr.columns]
            return {"columns": list(corr.columns), "cells": cells}
        except Exception:
            return None

    @staticmethod
    def identify_drivers(df: pd.DataFrame, columns_meta: List[Dict[str, Any]], evidence_engine: EvidenceEngine) -> List[DiagnosticDriver]:
        drivers: List[DiagnosticDriver] = []
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] in ["monetary", "metric", "count"]]
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category"]

        if not num_cols:
            num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if not num_cols:
            return []

        target_metric = num_cols[0]

        # Categorical drivers via ANOVA
        for cat in cat_cols:
            groups = [grp[target_metric].dropna().values for _, grp in df.groupby(cat) if len(grp[target_metric].dropna()) > 3]
            if len(groups) < 2:
                continue
            try:
                f_val, p_val = stats.f_oneway(*groups)
                if np.isnan(f_val) or p_val >= 0.1:
                    continue
                grand_mean = df[target_metric].mean()
                ss_between = sum(len(g) * (np.mean(g) - grand_mean) ** 2 for g in groups)
                ss_total = sum((df[target_metric].dropna() - grand_mean) ** 2)
                eta_sq = (ss_between / ss_total * 100.0) if ss_total > 0 else 0.0

                group_means = {}
                group_counts = {}
                for name, grp in df.groupby(cat):
                    s = pd.to_numeric(grp[target_metric], errors="coerce").dropna()
                    if len(s) > 0:
                        group_means[str(name)] = round(float(s.mean()), 2)
                        group_counts[str(name)] = len(s)

                evi_id = evidence_engine.register_evidence(
                    metric_name=f"ANOVA: {cat} → {target_metric}",
                    source_columns=[cat, target_metric],
                    calculation_formula="ANOVA_F_Test(between/within)",
                    aggregation_method="One-way ANOVA",
                    sample_values=[round(float(np.mean(g)), 2) for g in groups[:5]],
                    calculated_value=float(f_val),
                    confidence_score=0.95,
                    verification_status="Verified",
                    verification_notes=f"F={f_val:.2f}, p={p_val:.4f}, η²={eta_sq:.1f}%"
                )
                drivers.append(DiagnosticDriver(
                    driver_name=cat, target_metric=target_metric,
                    impact_score=round(min(1.0, float(f_val) / 20.0), 2),
                    variance_explained_pct=round(float(eta_sq), 1),
                    direction="Segment Differentiation",
                    narrative=f"'{cat}' segments explain ~{round(eta_sq, 1)}% of variance in '{target_metric}' (F={f_val:.2f}, p={p_val:.4f}).",
                    evidence_id=evi_id,
                    group_means=group_means,
                    group_counts=group_counts
                ))
            except Exception:
                continue

        # Numeric drivers via R²
        for other_num in num_cols[1:6]:
            sub = df[[other_num, target_metric]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(sub) < 10:
                continue
            try:
                r, p = stats.pearsonr(sub[other_num], sub[target_metric])
                if np.isnan(r) or abs(r) <= 0.2:
                    continue
                r2_pct = (r ** 2) * 100.0
                evi_id = evidence_engine.register_evidence(
                    metric_name=f"Driver R²: {other_num} → {target_metric}",
                    source_columns=[other_num, target_metric],
                    calculation_formula=f"R²({other_num}, {target_metric})",
                    aggregation_method="Bivariate R²",
                    sample_values=sub[other_num].head(5).tolist(),
                    calculated_value=float(r2_pct),
                    confidence_score=0.9,
                    verification_status="Verified",
                    verification_notes=f"r={r:.3f}, R²={r2_pct:.1f}%, p={p:.4f}"
                )
                drivers.append(DiagnosticDriver(
                    driver_name=other_num, target_metric=target_metric,
                    impact_score=round(float(r), 2),
                    variance_explained_pct=round(float(r2_pct), 1),
                    direction="Positive Driver" if r > 0 else "Inverse Driver",
                    narrative=f"'{other_num}' explains {round(r2_pct, 1)}% of variance in '{target_metric}' (r={round(r, 3)}, p={round(p, 4)}).",
                    evidence_id=evi_id
                ))
            except Exception:
                continue

        drivers.sort(key=lambda x: x.variance_explained_pct, reverse=True)
        return drivers

    @staticmethod
    def detect_anomalies(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        anomalies = []
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        for col in num_cols:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) < 10:
                continue
            mean, std = s.mean(), s.std()
            if std > 0:
                z_scores = np.abs((s - mean) / std)
                outlier_mask = z_scores > 3.0
                outlier_count = int(outlier_mask.sum())
                if outlier_count:
                    anomalies.append({
                        "column": col,
                        "anomaly_count": outlier_count,
                        "percentage": round(outlier_count / len(s) * 100, 2),
                        "threshold_z": 3.0,
                        "sample_extreme_values": [round(float(v), 2) for v in s[outlier_mask].head(5).tolist()],
                        "detection_method": "Z-score (|z| > 3.0)",
                        "mean": round(float(mean), 2),
                        "std": round(float(std), 2)
                    })
        return anomalies

    @staticmethod
    def generate_anomaly_details(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detailed anomaly investigation with before/after context."""
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        date_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "datetime"]
        results = []

        for col in num_cols:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) < 10:
                continue
            mean, std = s.mean(), s.std()
            if std == 0:
                continue
            z_scores = np.abs((s - mean) / std)
            outlier_idx = s[z_scores > 3.0].index

            if len(outlier_idx) == 0:
                continue

            # IQR method cross-check
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            iqr_outliers = s[(s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)]

            detail = {
                "column": col,
                "z_score_outliers": len(outlier_idx),
                "iqr_outliers": len(iqr_outliers),
                "normal_range": [round(float(mean - 3 * std), 2), round(float(mean + 3 * std), 2)],
                "iqr_range": [round(float(q1 - 1.5 * iqr), 2), round(float(q3 + 1.5 * iqr), 2)],
                "outlier_values": [round(float(v), 2) for v in s.loc[outlier_idx].head(10).tolist()],
                "severity": "High" if len(outlier_idx) / len(s) > 0.05 else "Medium" if len(outlier_idx) / len(s) > 0.01 else "Low"
            }

            # Before/after comparison if date column exists
            if date_cols:
                try:
                    temp = df[[date_cols[0], col]].copy()
                    temp[date_cols[0]] = pd.to_datetime(temp[date_cols[0]], errors="coerce")
                    temp[col] = pd.to_numeric(temp[col], errors="coerce")
                    temp = temp.dropna().sort_values(by=date_cols[0])
                    mid = len(temp) // 2
                    detail["before_mean"] = round(float(temp[col].iloc[:mid].mean()), 2)
                    detail["after_mean"] = round(float(temp[col].iloc[mid:].mean()), 2)
                    detail["before_anomaly_count"] = int((np.abs((temp[col].iloc[:mid] - mean) / std) > 3.0).sum())
                    detail["after_anomaly_count"] = int((np.abs((temp[col].iloc[mid:] - mean) / std) > 3.0).sum())
                # amazonq-ignore-next-line
                except Exception:
                    pass

            results.append(detail)
        return results

    @staticmethod
    def generate_box_plots(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        results = []

        for num_col in num_cols:
            s = pd.to_numeric(df[num_col], errors="coerce").dropna()
            if len(s) < 5:
                continue
            q1, q2, q3 = float(s.quantile(0.25)), float(s.median()), float(s.quantile(0.75))
            iqr = q3 - q1
            whisker_low = float(s[s >= q1 - 1.5 * iqr].min())
            whisker_high = float(s[s <= q3 + 1.5 * iqr].max())
            outliers = [round(float(v), 2) for v in s[(s < whisker_low) | (s > whisker_high)].head(20).tolist()]

            box = {
                "chart_type": "box_plot",
                "title": f"Box Plot — {num_col}",
                "column": num_col,
                "overall": {
                    "min": round(float(s.min()), 2), "q1": round(q1, 2), "median": round(q2, 2),
                    "q3": round(q3, 2), "max": round(float(s.max()), 2),
                    "mean": round(float(s.mean()), 2), "outliers": outliers
                }
            }

            # By category if available
            if cat_cols:
                cat_col = cat_cols[0]
                n_unique = df[cat_col].nunique()
                if 2 <= n_unique <= 15:
                    by_segment = []
                    for seg, grp in df.groupby(cat_col):
                        gs = pd.to_numeric(grp[num_col], errors="coerce").dropna()
                        if len(gs) < 3:
                            continue
                        gq1, gq2, gq3 = float(gs.quantile(0.25)), float(gs.median()), float(gs.quantile(0.75))
                        giqr = gq3 - gq1
                        by_segment.append({
                            "segment": str(seg),
                            "min": round(float(gs.min()), 2), "q1": round(gq1, 2),
                            "median": round(gq2, 2), "q3": round(gq3, 2),
                            "max": round(float(gs.max()), 2), "mean": round(float(gs.mean()), 2),
                            "count": len(gs)
                        })
                    if by_segment:
                        box["by_segment"] = by_segment
                        box["segment_dimension"] = cat_col

            results.append(box)
        return results

    @staticmethod
    def generate_scatter_plots(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if len(num_cols) < 2:
            return []

        results = []
        for i in range(len(num_cols)):
            for j in range(i + 1, len(num_cols)):
                col_a, col_b = num_cols[i], num_cols[j]
                sub = df[[col_a, col_b]].apply(pd.to_numeric, errors="coerce").dropna()
                if len(sub) < 5:
                    continue
                try:
                    r, p = stats.pearsonr(sub[col_a], sub[col_b])
                    # Downsample for payload size
                    sample = sub.sample(min(200, len(sub)), random_state=42)
                    points = [{"x": round(float(row[col_a]), 3), "y": round(float(row[col_b]), 3)}
                              for _, row in sample.iterrows()]
                    # Trend line
                    slope, intercept, _, _, _ = stats.linregress(sub[col_a], sub[col_b])
                    x_min, x_max = float(sub[col_a].min()), float(sub[col_a].max())
                    trend_line = [
                        {"x": round(x_min, 3), "y": round(float(slope * x_min + intercept), 3)},
                        {"x": round(x_max, 3), "y": round(float(slope * x_max + intercept), 3)}
                    ]
                    results.append({
                        "chart_type": "scatter",
                        "title": f"{col_a} vs {col_b}",
                        "x_axis": col_a, "y_axis": col_b,
                        "pearson_r": round(float(r), 3),
                        "p_value": round(float(p), 5),
                        "n": len(sub),
                        "points": points,
                        "trend_line": trend_line
                    })
                except Exception:
                    continue
        return results

    @staticmethod
    def generate_pareto_charts(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if not cat_cols or not num_cols:
            return []

        results = []
        for cat_col in cat_cols:
            for num_col in num_cols:
                try:
                    grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).head(20)
                    total = grouped.sum()
                    if total == 0:
                        continue
                    cumulative_pct = 0.0
                    items = []
                    for cat, val in grouped.items():
                        share = float(val) / total * 100
                        cumulative_pct += share
                        items.append({
                            "category": str(cat),
                            "value": round(float(val), 2),
                            "share_pct": round(share, 1),
                            "cumulative_pct": round(cumulative_pct, 1)
                        })
                    # Find 80% threshold
                    threshold_idx = next((i for i, item in enumerate(items) if item["cumulative_pct"] >= 80), len(items) - 1)
                    results.append({
                        "chart_type": "pareto",
                        "title": f"Pareto — {cat_col} by {num_col}",
                        "dimension": cat_col, "metric": num_col,
                        "items": items,
                        "pareto_80_threshold_index": threshold_idx,
                        "pareto_insight": f"Top {threshold_idx + 1} {cat_col}(s) account for 80% of total {num_col}."
                    })
                except Exception:
                    continue
        return results

    @staticmethod
    def generate_waterfall_charts(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Waterfall decomposition of a metric by category contributions."""
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] in ["monetary", "metric", "count"]]
        if not cat_cols or not num_cols:
            return []

        results = []
        cat_col, num_col = cat_cols[0], num_cols[0]
        try:
            grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).head(10)
            total = grouped.sum()
            running = 0.0
            bars = []
            for cat, val in grouped.items():
                bars.append({
                    "label": str(cat),
                    "value": round(float(val), 2),
                    "start": round(running, 2),
                    "end": round(running + float(val), 2),
                    "share_pct": round(float(val) / total * 100, 1) if total else 0.0
                })
                running += float(val)
            bars.append({"label": "Total", "value": round(total, 2), "start": 0.0, "end": round(total, 2), "share_pct": 100.0})
            results.append({
                "chart_type": "waterfall",
                "title": f"{num_col} Decomposition by {cat_col}",
                "dimension": cat_col, "metric": num_col,
                "bars": bars
            })
        # amazonq-ignore-next-line
        except Exception:
            pass
        return results
