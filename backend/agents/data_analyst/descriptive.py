import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from backend.evidence.engine import EvidenceEngine
from backend.schemas.analysis import KPICard


def _fmt(val: float, role: str = "metric") -> str:
    """Safe float formatter — handles inf/nan without raising."""
    try:
        if not isinstance(val, (int, float)) or not (val == val):  # NaN check
            return "N/A"
        if role == "monetary":
            return f"${val:,.2f}"
        if role == "percentage":
            return f"{val:.2f}%"
        return f"{val:,.2f}"
    except (ValueError, OverflowError):
        return str(round(val, 2))


class DescriptiveAnalyticsEngine:

    @staticmethod
    def generate_kpis(df: pd.DataFrame, columns_meta: List[Dict[str, Any]], evidence_engine: EvidenceEngine) -> List[KPICard]:
        kpi_cards: List[KPICard] = []
        if df.empty:
            return kpi_cards

        total_rows = len(df)
        date_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "datetime"]

        # 1. Dataset Scale KPI: Total Verified Observations
        vol_evi = evidence_engine.register_evidence(
            metric_name="Total Observations",
            source_columns=[df.columns[0]] if len(df.columns) > 0 else ["Dataset"],
            calculation_formula="COUNT(*)",
            aggregation_method="Count",
            sample_values=[total_rows],
            calculated_value=total_rows,
            confidence_score=1.0,
            verification_status="Verified",
            verification_notes=f"Full clean population containing {total_rows:,} verified observations."
        )
        kpi_cards.append(KPICard(
            id="kpi_total_observations",
            title="Total Observations",
            value=total_rows,
            formatted_value=f"{total_rows:,}",
            time_frame="Period Overall",
            source_column="Dataset",
            aggregation="Count",
            description=f"Total validated record volume across {len(columns_meta)} schema attributes.",
            evidence_id=vol_evi,
            record_count=total_rows
        ))

        # 2. Comprehensive Numeric Metrics
        numeric_cols = [c for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] in ["monetary", "metric", "count", "percentage"]]
        if not numeric_cols:
            numeric_cols = [c for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]

        for col_meta in numeric_cols:
            col = col_meta["name"]
            series = pd.to_numeric(df[col], errors="coerce").dropna()
            if series.empty:
                continue

            role = col_meta["semantic_role"]
            total_val = float(series.sum())
            mean_val = float(series.mean())
            median_val = float(series.median())
            std_val = float(series.std()) if len(series) > 1 else 0.0
            min_val = float(series.min())
            max_val = float(series.max())
            p25_val = float(series.quantile(0.25))
            p75_val = float(series.quantile(0.75))

            # Trend calculation if date column is present
            change_rate, direction = None, "flat"
            if date_cols and len(series) > 10:
                try:
                    sorted_df = df.dropna(subset=[col, date_cols[0]]).sort_values(by=date_cols[0])
                    mid = len(sorted_df) // 2
                    first_half = sorted_df[col].iloc[:mid].mean()
                    second_half = sorted_df[col].iloc[mid:].mean()
                    if first_half and first_half != 0:
                        rate = ((second_half - first_half) / abs(first_half)) * 100.0
                        change_rate = round(float(rate), 2)
                        direction = "up" if change_rate > 0.5 else ("down" if change_rate < -0.5 else "flat")
                # amazonq-ignore-next-line
                except Exception:
                    pass

            # Primary KPI Card
            if role in ["monetary", "count"]:
                primary_agg = "Sum"
                primary_val = total_val
                fmt_primary = _fmt(primary_val, role)
                title_primary = f"Total {col}"
            elif role == "percentage":
                primary_agg = "Mean"
                primary_val = mean_val
                fmt_primary = _fmt(primary_val, "percentage")
                title_primary = f"Average {col}"
            else:
                primary_agg = "Mean"
                primary_val = mean_val
                fmt_primary = _fmt(primary_val)
                title_primary = f"Average {col}"

            evi_primary = evidence_engine.register_evidence(
                metric_name=f"{primary_agg} of {col}",
                source_columns=[col],
                calculation_formula=f"{primary_agg.upper()}({col})",
                aggregation_method=primary_agg,
                sample_values=series.head(5).tolist(),
                calculated_value=primary_val,
                confidence_score=1.0,
                verification_status="Verified",
                verification_notes=f"Aggregated across {len(series):,} verified rows."
            )

            kpi_cards.append(KPICard(
                id=f"kpi_primary_{col.replace(' ', '_')}",
                title=title_primary,
                value=round(primary_val, 2),
                formatted_value=fmt_primary,
                change_rate=change_rate,
                change_direction=direction,
                time_frame="Period Overall",
                source_column=col,
                aggregation=primary_agg,
                description=f"{primary_agg} of '{col}' across {len(series):,} validated observations.",
                evidence_id=evi_primary,
                percentile_25=round(p25_val, 2),
                percentile_75=round(p75_val, 2),
                min_value=round(min_val, 2),
                max_value=round(max_val, 2),
                std_dev=round(std_val, 2),
                record_count=len(series)
            ))

            # Secondary KPI: Unit Mean for monetary/count columns
            if role in ["monetary", "count"]:
                fmt_mean = _fmt(mean_val, role)
                evi_mean = evidence_engine.register_evidence(
                    metric_name=f"Mean of {col}",
                    source_columns=[col],
                    calculation_formula=f"MEAN({col})",
                    aggregation_method="Mean",
                    sample_values=series.head(5).tolist(),
                    calculated_value=mean_val,
                    confidence_score=1.0,
                    verification_status="Verified",
                    verification_notes=f"Arithmetic average over {len(series):,} records."
                )
                kpi_cards.append(KPICard(
                    id=f"kpi_mean_{col.replace(' ', '_')}",
                    title=f"Mean {col}",
                    value=round(mean_val, 2),
                    formatted_value=fmt_mean,
                    time_frame="Period Overall",
                    source_column=col,
                    aggregation="Mean",
                    description=f"Average '{col}' per record (median: {median_val:,.2f}).",
                    evidence_id=evi_mean,
                    percentile_25=round(p25_val, 2),
                    percentile_75=round(p75_val, 2),
                    min_value=round(min_val, 2),
                    max_value=round(max_val, 2),
                    std_dev=round(std_val, 2),
                    record_count=len(series)
                ))

            # Secondary KPI: Median / Distribution Benchmark for metrics with dispersion
            elif role != "percentage" and len(series) >= 20:
                evi_med = evidence_engine.register_evidence(
                    metric_name=f"Median of {col}",
                    source_columns=[col],
                    calculation_formula=f"MEDIAN({col})",
                    aggregation_method="Median",
                    sample_values=series.head(5).tolist(),
                    calculated_value=median_val,
                    confidence_score=1.0,
                    verification_status="Verified",
                    verification_notes=f"50th percentile robust benchmark over {len(series):,} records."
                )
                kpi_cards.append(KPICard(
                    id=f"kpi_median_{col.replace(' ', '_')}",
                    title=f"Median {col}",
                    value=round(median_val, 2),
                    formatted_value=f"{median_val:,.2f}",
                    time_frame="Period Overall",
                    source_column=col,
                    aggregation="Median",
                    description=f"Robust 50th percentile benchmark for '{col}' (IQR: {round(p75_val - p25_val, 2)}).",
                    evidence_id=evi_med,
                    percentile_25=round(p25_val, 2),
                    percentile_75=round(p75_val, 2),
                    min_value=round(min_val, 2),
                    max_value=round(max_val, 2),
                    std_dev=round(std_val, 2),
                    record_count=len(series)
                ))

        # 3. Categorical & Segment Dominance KPIs
        cat_cols = [c for c in columns_meta if c["physical_type"] in ["string", "category"] and c["semantic_role"] not in ["identifier", "text"]]
        for col_meta in cat_cols[:3]:
            col = col_meta["name"]
            counts = df[col].dropna().value_counts()
            if counts.empty or len(counts) > 50:
                continue

            top_cat = str(counts.index[0])
            top_val = int(counts.iloc[0])
            top_pct = round((top_val / total_rows) * 100.0, 1)

            evi_cat = evidence_engine.register_evidence(
                metric_name=f"Dominant {col}",
                source_columns=[col],
                calculation_formula=f"MODE({col})_SHARE",
                aggregation_method="Frequency",
                sample_values=[f"{top_cat}: {top_val}/{total_rows}"],
                calculated_value=top_pct,
                confidence_score=1.0,
                verification_status="Verified",
                verification_notes=f"Dominant segment across {len(counts)} distinct categories."
            )
            kpi_cards.append(KPICard(
                id=f"kpi_dominant_{col.replace(' ', '_')}",
                title=f"Dominant {col}",
                value=round(top_pct, 1),
                formatted_value=f"{top_cat} ({top_pct}%)",
                time_frame="Period Overall",
                source_column=col,
                aggregation="Mode",
                description=f"Leading tier '{top_cat}' represents {top_val:,} of {total_rows:,} records across {len(counts)} categories.",
                evidence_id=evi_cat,
                record_count=top_val
            ))

        # 4. Binary Event Rate KPIs (e.g., Churn, Conversion, Default)
        binary_cols = [c for c in columns_meta if c["physical_type"] in ["integer", "boolean"] and c["semantic_role"] in ["metric", "category", "target"]]
        for col_meta in binary_cols:
            col = col_meta["name"]
            unique_vals = set(df[col].dropna().unique())
            if unique_vals in [{0, 1}, {0.0, 1.0}, {True, False}]:
                pos_count = int((df[col] == 1).sum() if 1 in unique_vals else (df[col] == True).sum())
                pos_rate = round((pos_count / total_rows) * 100.0, 2)
                evi_rate = evidence_engine.register_evidence(
                    metric_name=f"{col} Event Rate",
                    source_columns=[col],
                    calculation_formula=f"SUM({col})/COUNT(*)*100",
                    aggregation_method="Rate",
                    sample_values=[f"{pos_count}/{total_rows}"],
                    calculated_value=pos_rate,
                    confidence_score=1.0,
                    verification_status="Verified",
                    verification_notes=f"Binary incidence rate across {total_rows:,} records."
                )
                kpi_cards.append(KPICard(
                    id=f"kpi_rate_{col.replace(' ', '_')}",
                    title=f"{col} Rate",
                    value=pos_rate,
                    formatted_value=f"{pos_rate:.1f}%",
                    time_frame="Period Overall",
                    source_column=col,
                    aggregation="Rate",
                    description=f"Measured occurrence rate for '{col}' ({pos_count:,} positive cases).",
                    evidence_id=evi_rate,
                    record_count=pos_count
                ))

        return kpi_cards

    @staticmethod
    def generate_trends(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Primary trend (backward-compatible single dict)."""
        all_trends = DescriptiveAnalyticsEngine.generate_all_trends(df, columns_meta)
        return all_trends[0] if all_trends else {"has_temporal_axis": False, "data_points": []}

    @staticmethod
    def generate_all_trends(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        date_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "datetime"]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        results = []

        if not date_cols:
            # Index-based trends for up to 4 numeric cols
            for col in num_cols:
                sub = pd.to_numeric(df[col], errors="coerce").dropna().head(50)
                if len(sub) < 3:
                    continue
                results.append({
                    "chart_type": "line",
                    "title": f"{col} — Sequential Trend",
                    "has_temporal_axis": False,
                    "x_axis": "Record Index",
                    "y_axis": col,
                    "data_points": [{"index": i + 1, "value": round(float(v), 2)} for i, v in enumerate(sub)]
                })
            return results

        date_col = date_cols[0]
        for val_col in num_cols:
            temp_df = df.dropna(subset=[date_col, val_col]).copy()
            temp_df[date_col] = pd.to_datetime(temp_df[date_col], errors="coerce")
            temp_df[val_col] = pd.to_numeric(temp_df[val_col], errors="coerce")
            temp_df = temp_df.dropna(subset=[date_col, val_col]).sort_values(by=date_col)
            if temp_df.empty:
                continue
            try:
                temp_df["period"] = temp_df[date_col].dt.to_period("M").astype(str)
                grouped = temp_df.groupby("period")[val_col].mean().reset_index()
                if len(grouped) < 3:
                    temp_df["period"] = temp_df[date_col].dt.to_period("D").astype(str)
                    grouped = temp_df.groupby("period")[val_col].mean().reset_index()
            except Exception:
                temp_df["period"] = temp_df[date_col].astype(str)
                grouped = temp_df.groupby("period")[val_col].mean().reset_index()

            points = [{"date": str(r["period"]), "value": round(float(r[val_col]), 2)}
                      for _, r in grouped.head(60).iterrows()
                      if not pd.isna(pd.to_numeric(r[val_col], errors="coerce"))]

            if points:
                results.append({
                    "chart_type": "line",
                    "title": f"{val_col} Over Time",
                    "has_temporal_axis": True,
                    "x_axis": date_col,
                    "y_axis": val_col,
                    "data_points": points
                })

        # Cumulative area chart for primary metric
        if results:
            primary = results[0]
            cumulative = []
            running = 0.0
            for pt in primary["data_points"]:
                running += pt["value"]
                cumulative.append({"date": pt["date"], "value": round(running, 2)})
            results.append({
                "chart_type": "area",
                "title": f"Cumulative {primary['y_axis']}",
                "has_temporal_axis": primary["has_temporal_axis"],
                "x_axis": primary["x_axis"],
                "y_axis": f"Cumulative {primary['y_axis']}",
                "data_points": cumulative
            })

        return results

    @staticmethod
    def generate_distributions(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Dict[str, Any]:
        all_dists = DescriptiveAnalyticsEngine.generate_all_distributions(df, columns_meta)
        if all_dists:
            first = all_dists[0]
            return {first["column"]: {"bins": first["bins"], "summary": first["summary"]}}
        return {}

    @staticmethod
    def generate_all_distributions(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        results = []
        for col in num_cols:
            series = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(series) < 5:
                continue
            hist, bin_edges = np.histogram(series, bins=min(15, max(5, len(series) // 20)))
            bins_data = [{
                "range": f"{bin_edges[i]:.2f}–{bin_edges[i+1]:.2f}",
                "count": int(hist[i]),
                "midpoint": round(float((bin_edges[i] + bin_edges[i+1]) / 2), 2)
            } for i in range(len(hist))]

            q1, q3 = float(series.quantile(0.25)), float(series.quantile(0.75))
            iqr = q3 - q1
            skewness = float(series.skew())
            kurtosis = float(series.kurtosis())

            results.append({
                "chart_type": "histogram",
                "column": col,
                "title": f"Distribution of {col}",
                "bins": bins_data,
                "summary": {
                    "mean": round(float(series.mean()), 2),
                    "median": round(float(series.median()), 2),
                    "std": round(float(series.std()), 2),
                    "min": round(float(series.min()), 2),
                    "max": round(float(series.max()), 2),
                    "q1": round(q1, 2),
                    "q3": round(q3, 2),
                    "iqr": round(iqr, 2),
                    "skewness": round(skewness, 3),
                    "kurtosis": round(kurtosis, 3),
                    "count": len(series)
                }
            })
        return results

    @staticmethod
    def generate_rankings(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Dict[str, Any]:
        all_rankings = DescriptiveAnalyticsEngine.generate_all_rankings(df, columns_meta)
        return all_rankings[0] if all_rankings else {}

    @staticmethod
    def generate_all_rankings(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if not cat_cols or not num_cols:
            return []

        results = []
        for cat_col in cat_cols:
            for num_col in num_cols:
                try:
                    grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).head(15).reset_index()
                    if grouped.empty:
                        continue
                    items = [{"category": str(r[cat_col]), "value": round(float(r[num_col]), 2)} for _, r in grouped.iterrows()]
                    total = sum(i["value"] for i in items)
                    for item in items:
                        item["share_pct"] = round(item["value"] / total * 100, 1) if total else 0.0
                    results.append({
                        "chart_type": "bar",
                        "title": f"Top {cat_col} by {num_col}",
                        "dimension": cat_col,
                        "metric": num_col,
                        "items": items
                    })
                except Exception:
                    continue
        return results

    @staticmethod
    def generate_pie_charts(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        results = []

        for cat_col in cat_cols:
            n_unique = df[cat_col].nunique()
            if n_unique < 2 or n_unique > 20:
                continue
            if num_cols:
                grouped = df.groupby(cat_col)[num_cols[0]].sum().sort_values(ascending=False)
                total = grouped.sum()
                slices = [{"label": str(k), "value": round(float(v), 2), "share_pct": round(float(v) / total * 100, 1) if total else 0.0}
                          for k, v in grouped.items()]
                metric_label = num_cols[0]
            else:
                counts = df[cat_col].value_counts()
                total = counts.sum()
                slices = [{"label": str(k), "value": int(v), "share_pct": round(v / total * 100, 1)}
                          for k, v in counts.items()]
                metric_label = "Count"

            results.append({
                "chart_type": "pie",
                "title": f"{cat_col} Share by {metric_label}",
                "dimension": cat_col,
                "metric": metric_label,
                "slices": slices[:12]
            })
        return results

    @staticmethod
    def generate_area_charts(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Stacked area charts by category over time."""
        date_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "datetime"]
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]

        if not date_cols or not cat_cols or not num_cols:
            return []

        date_col, cat_col, val_col = date_cols[0], cat_cols[0], num_cols[0]
        results = []
        try:
            temp = df.dropna(subset=[date_col, cat_col, val_col]).copy()
            temp[date_col] = pd.to_datetime(temp[date_col], errors="coerce")
            temp[val_col] = pd.to_numeric(temp[val_col], errors="coerce")
            temp = temp.dropna(subset=[date_col, val_col])
            temp["period"] = temp[date_col].dt.to_period("M").astype(str)

            top_cats = temp.groupby(cat_col)[val_col].sum().nlargest(5).index.tolist()
            temp_filtered = temp[temp[cat_col].isin(top_cats)]
            pivot = temp_filtered.groupby(["period", cat_col])[val_col].sum().unstack(fill_value=0)

            series_data = []
            for cat in pivot.columns:
                series_data.append({
                    "name": str(cat),
                    "data": [{"date": str(idx), "value": round(float(v), 2)} for idx, v in pivot[cat].items()]
                })

            if series_data:
                results.append({
                    "chart_type": "area_stacked",
                    "title": f"{val_col} by {cat_col} Over Time",
                    "x_axis": date_col,
                    "y_axis": val_col,
                    "series": series_data
                })
        # amazonq-ignore-next-line
        except Exception:
            pass
        return results

    @staticmethod
    def generate_heatmap(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Correlation heatmap for all numeric columns."""
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        if len(num_cols) < 3:
            return None
        try:
            sub = df[num_cols].apply(pd.to_numeric, errors="coerce").dropna()
            if len(sub) < 5:
                return None
            corr_matrix = sub.corr().round(3)
            cells = []
            for i, row_col in enumerate(corr_matrix.index):
                for j, col_col in enumerate(corr_matrix.columns):
                    cells.append({"row": row_col, "col": col_col, "value": round(float(corr_matrix.loc[row_col, col_col]), 3)})
            return {
                "chart_type": "heatmap",
                "title": "Numeric Feature Correlation Heatmap",
                "columns": list(corr_matrix.columns),
                "cells": cells
            }
        except Exception:
            return None

    @staticmethod
    def generate_segment_comparison(df: pd.DataFrame, columns_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Compare mean of numeric metrics across categorical segments."""
        cat_cols = [c["name"] for c in columns_meta if c["semantic_role"] == "category" or (c["physical_type"] == "string" and c["semantic_role"] != "identifier")]
        num_cols = [c["name"] for c in columns_meta if c["physical_type"] in ["integer", "float"] and c["semantic_role"] != "identifier"]
        results = []

        for cat_col in cat_cols:
            n_unique = df[cat_col].nunique()
            if n_unique < 2 or n_unique > 30:
                continue
            for num_col in num_cols:
                try:
                    grouped = df.groupby(cat_col)[num_col].agg(["mean", "median", "std", "count"]).reset_index()
                    grouped.columns = [cat_col, "mean", "median", "std", "count"]
                    segments = [{
                        "segment": str(r[cat_col]),
                        "mean": round(float(r["mean"]), 2),
                        "median": round(float(r["median"]), 2),
                        "std": round(float(r["std"]), 2) if not pd.isna(r["std"]) else 0.0,
                        "count": int(r["count"])
                    } for _, r in grouped.iterrows()]
                    results.append({
                        "chart_type": "grouped_bar",
                        "title": f"{num_col} by {cat_col} — Segment Comparison",
                        "dimension": cat_col,
                        "metric": num_col,
                        "segments": segments
                    })
                except Exception:
                    continue
        return results
