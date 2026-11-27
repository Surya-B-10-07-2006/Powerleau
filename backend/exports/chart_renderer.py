import json
import logging
import os
from typing import Any, Dict, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

logger = logging.getLogger(__name__)

_MISSING = "Not available - insufficient/unsupported data"


def _normalize_item(item: Any) -> Dict[str, Any]:
    """Coerce any chart data item into a dict safe for .get() calls."""
    if isinstance(item, dict):
        return item
    if isinstance(item, str):
        # Try to parse JSON strings that were accidentally stringified
        try:
            parsed = json.loads(item)
            if isinstance(parsed, dict):
                return parsed
        except (ValueError, TypeError):
            pass
        return {"label": item, "value": 0}
    if isinstance(item, (int, float)):
        return {"value": item}
    return {}


def _coerce_to_dict(value: Any) -> Optional[Dict[str, Any]]:
    """Safely coerce a value to a dict; parse JSON strings; return None for irrecoverable types."""
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except (ValueError, TypeError):
            pass
    return None


def _chart_data(visualization: Dict[str, Any]):
    raw = (
        visualization.get("data")
        or visualization.get("data_points")
        or visualization.get("items")
        or visualization.get("bins")
        or visualization.get("points")
        or visualization.get("segments")
        or visualization.get("slices")
        or visualization.get("bars")
        or []
    )
    if isinstance(raw, list):
        return [_normalize_item(i) for i in raw]
    return raw


def _label(item: Dict[str, Any]) -> str:
    return str(item.get("label") or item.get("category") or item.get("segment") or item.get("feature_name") or item.get("resource") or item.get("action") or item.get("model") or item.get("range") or "")


def render_visualization(visualization: Dict[str, Any], output_path: str) -> Optional[str]:
    try:
        return _render_visualization_inner(visualization, output_path)
    except Exception as exc:
        chart_type = visualization.get("chart_type", "unknown") if isinstance(visualization, dict) else "unknown"
        title = visualization.get("title", "") if isinstance(visualization, dict) else ""
        logger.warning("Skipping chart '%s' (%s) due to render error: %s", title, chart_type, exc)
        return None


def _render_visualization_inner(visualization: Dict[str, Any], output_path: str) -> Optional[str]:
    chart_type = visualization.get("chart_type", "")
    title = visualization.get("title", "Verified Analysis")
    data = _chart_data(visualization)
    if not data and chart_type not in {"heatmap", "confusion_matrix", "sensitivity", "prediction_distribution"}:
        return None

    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#f8fafc")
    color = "#2563eb"

    if chart_type in {"pie", "donut"}:
        if isinstance(data, dict):
            data = [{"label": str(k), "value": v} for k, v in data.items()]
        labels = [_label(item) for item in data]
        values = [float(item.get("value", 0)) for item in data]
        if not values or sum(values) == 0:
            plt.close(fig)
            return None
        wedges, *_ = ax.pie(
            values,
            labels=labels if len(labels) <= 6 else None,
            autopct="%1.1f%%" if len(labels) <= 6 else None,
            startangle=90,
            colors=plt.cm.Blues(np.linspace(0.45, 0.9, max(1, len(values))))
        )
        if chart_type == "donut":
            ax.add_artist(plt.Circle((0, 0), 0.55, color="white"))
        if len(labels) > 6 and wedges:
            # Pass the actual patch handles so matplotlib does not warn about missing artists
            ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
        ax.axis("equal")
    elif chart_type == "heatmap":
        cells = visualization.get("cells", [])
        columns = visualization.get("columns", [])
        if not columns:
            plt.close(fig)
            return None
        matrix = np.zeros((len(columns), len(columns)))
        index = {name: position for position, name in enumerate(columns)}
        for cell in cells:
            if cell.get("row") in index and cell.get("col") in index:
                matrix[index[cell["row"]], index[cell["col"]]] = float(cell.get("value", 0))
        image = ax.imshow(matrix, cmap="Blues", vmin=-1, vmax=1, aspect="auto")
        ax.set_xticks(range(len(columns)), columns, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(columns)), columns, fontsize=8)
        fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    elif chart_type == "confusion_matrix":
        raw = visualization.get("data", visualization)
        matrix = raw.get("matrix", []) if isinstance(raw, dict) else []
        labels = raw.get("labels", []) if isinstance(raw, dict) else []
        if not matrix:
            plt.close(fig)
            return None
        image = ax.imshow(matrix, cmap="Blues")
        ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
        ax.set_yticks(range(len(labels)), labels)
        for row_index, row in enumerate(matrix):
            for column_index, value in enumerate(row):
                ax.text(column_index, row_index, str(value), ha="center", va="center")
        fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    elif chart_type == "prediction_distribution":
        # Defensively coerce data — it may arrive as a JSON string after DB round-trip
        raw_dist = visualization.get("data")
        if isinstance(raw_dist, str):
            raw_dist = _coerce_to_dict(raw_dist)
        if raw_dist is None:
            raw_dist = visualization
        items = []
        if isinstance(raw_dist, dict):
            bins_val = raw_dist.get("bins")
            counts_val = raw_dist.get("counts")
            items_val = raw_dist.get("items")
            if isinstance(bins_val, list) and bins_val:
                for b in bins_val:
                    if isinstance(b, dict):
                        rng = str(b.get("range") or b.get("label") or b.get("category") or "")
                        cnt = float(b.get("count", b.get("value", 0)) or 0)
                        items.append({"label": rng, "value": cnt})
                    elif isinstance(b, str):
                        items.append({"label": b, "value": 0})
            elif isinstance(counts_val, dict) and counts_val:
                for k, v in counts_val.items():
                    try:
                        items.append({"label": str(k), "value": float(v or 0)})
                    except (ValueError, TypeError):
                        items.append({"label": str(k), "value": 0})
            elif isinstance(items_val, list) and items_val:
                items = [_normalize_item(i) for i in items_val]
        elif isinstance(raw_dist, list):
            for i in raw_dist:
                if isinstance(i, dict):
                    rng = str(i.get("range") or i.get("label") or i.get("category") or "")
                    try:
                        cnt = float(i.get("count", i.get("value", 0)) or 0)
                    except (ValueError, TypeError):
                        cnt = 0.0
                    items.append({"label": rng, "value": cnt})
                else:
                    items.append(_normalize_item(i))

        if not items:
            plt.close(fig)
            return None

        labels = [item["label"] for item in items]
        values = [float(item.get("value", 0)) for item in items]
        positions = np.arange(len(labels))
        ax.bar(positions, values, color="#d97706", edgecolor="#b45309", width=0.55, alpha=0.9, label="Predicted count")
        ax.set_xticks(positions)
        ax.set_xticklabels([lbl if len(lbl) <= 22 else f"{lbl[:19]}..." for lbl in labels], rotation=30, ha="right", fontsize=8)
        ax.set_xlabel(visualization.get("x_axis", "Prediction Class / Range"), fontsize=8)
        ax.set_ylabel(visualization.get("y_axis", "Count"), fontsize=8)
        ax.grid(axis="y", alpha=0.2)
        handles, leg_labels = ax.get_legend_handles_labels()
        valid_labels = [lbl for lbl in leg_labels if lbl and not lbl.startswith("_")]
        if handles and valid_labels:
            ax.legend(loc="upper left", frameon=False, fontsize=8)
    elif chart_type == "sensitivity":
        # Defensively coerce data — it may arrive as a JSON string after DB round-trip
        raw_sens = visualization.get("data")
        if isinstance(raw_sens, str):
            raw_sens = _coerce_to_dict(raw_sens)
        # Treat any falsy non-None value (e.g. 0, False, empty string) as missing data
        if not raw_sens and raw_sens is not None:
            plt.close(fig)
            return None
        if raw_sens is None:
            raw_sens = visualization
        features_list = []
        if isinstance(raw_sens, dict):
            features_val = raw_sens.get("features")
            curve_val = raw_sens.get("sensitivity_curve")
            if isinstance(features_val, list):
                features_list = features_val
            elif isinstance(curve_val, list):
                features_list = [{"feature": visualization.get("title", "Sensitivity"), "sensitivity_curve": curve_val}]
        elif isinstance(raw_sens, list):
            if raw_sens and isinstance(raw_sens[0], dict) and "sensitivity_curve" in raw_sens[0]:
                features_list = raw_sens
            elif raw_sens and isinstance(raw_sens[0], dict) and ("delta_pct" in raw_sens[0] or "target_effect_pct" in raw_sens[0]):
                features_list = [{"feature": "Modeled Effect", "sensitivity_curve": raw_sens}]

        valid_curves = []
        for feat in features_list:
            if not isinstance(feat, dict):
                continue
            curve = feat.get("sensitivity_curve")
            if not isinstance(curve, list):
                continue
            curve_pts = [
                pt for pt in curve
                if isinstance(pt, dict) and "delta_pct" in pt
            ]
            if curve_pts:
                feat_name = str(feat.get("feature") or feat.get("feature_name") or feat.get("name") or "Driver")
                valid_curves.append({"name": feat_name, "points": curve_pts})

        if not valid_curves:
            plt.close(fig)
            return None

        palette = ["#0f766e", "#2563eb", "#d97706", "#7c3aed", "#dc2626"]
        for idx, item in enumerate(valid_curves[:4]):
            pts = item["points"]
            try:
                x_pts = [float(p.get("delta_pct", 0)) for p in pts]
                y_pts = [float(p.get("target_effect_pct", 0)) for p in pts]
            except (ValueError, TypeError, ZeroDivisionError):
                continue
            c = palette[idx % len(palette)]
            ax.plot(x_pts, y_pts, marker="o", markersize=3.5, label=item["name"], color=c, linewidth=1.8)

        ax.axhline(0, color="#94a3b8", linestyle="--", linewidth=0.8)
        ax.axvline(0, color="#94a3b8", linestyle="--", linewidth=0.8)
        ax.set_xlabel("Driver Perturbation (%)", fontsize=8)
        target_name = (raw_sens.get("target") if isinstance(raw_sens, dict) else None) or "Target"
        ax.set_ylabel(f"Response ({target_name} %)", fontsize=8)
        ax.grid(True, alpha=0.2)
        handles, leg_labels = ax.get_legend_handles_labels()
        valid_labels = [lbl for lbl in leg_labels if lbl and not lbl.startswith("_")]
        if handles and valid_labels:
            ax.legend(loc="upper left", frameon=False, fontsize=8)
    elif chart_type in {"line", "area", "forecast", "actual_vs_predicted", "residual_analysis", "prediction_interval", "roc_curve", "pr_curve", "calibration"}:
        if chart_type == "forecast":
            raw_fc = visualization.get("data", visualization)
            history = raw_fc.get("history", []) if isinstance(raw_fc, dict) else []
            future = raw_fc.get("forecast", []) if isinstance(raw_fc, dict) else []
            ax.plot([item.get("period") for item in history], [item.get("actual") for item in history], label="Actual", color="#2563eb")
            ax.plot([item.get("period") for item in future], [item.get("forecast") for item in future], label="Forecast", color="#d97706")
            ax.fill_between([item.get("period") for item in future], [item.get("lower_95") for item in future], [item.get("upper_95") for item in future], color="#d97706", alpha=0.15, label="95% interval")
        elif chart_type == "actual_vs_predicted":
            raw_avp = visualization.get("data", visualization)
            points = raw_avp.get("points", []) if isinstance(raw_avp, dict) else []
            ax.scatter([item.get("actual") for item in points], [item.get("predicted") for item in points], color=color, alpha=0.7, label="Held-out observations")
            ax.set_xlabel("Actual", fontsize=8)
            ax.set_ylabel("Predicted", fontsize=8)
        elif chart_type == "residual_analysis":
            raw_res = visualization.get("data", visualization)
            values = raw_res.get("residual_sample", []) if isinstance(raw_res, dict) else []
            ax.scatter(range(1, len(values) + 1), values, color="#dc2626", alpha=0.75, label="Residuals")
            ax.axhline(0, color="#475569", linewidth=1, linestyle="--")
            ax.set_xlabel("Held-out observation", fontsize=8)
            ax.set_ylabel("Residual", fontsize=8)
        elif chart_type == "prediction_interval":
            raw_pi = visualization.get("data", visualization)
            pts = raw_pi.get("points", []) if isinstance(raw_pi, dict) else []
            if not pts and isinstance(data, list):
                pts = data
            if isinstance(pts, list) and pts:
                x_vals = [p.get("x", idx + 1) if isinstance(p, dict) else idx + 1 for idx, p in enumerate(pts)]
                y_pred = [float(p.get("predicted", 0)) if isinstance(p, dict) else 0.0 for p in pts]
                y_low = [float(p.get("lower_95", y_pred[idx])) if isinstance(p, dict) else y_pred[idx] for idx, p in enumerate(pts)]
                y_high = [float(p.get("upper_95", y_pred[idx])) if isinstance(p, dict) else y_pred[idx] for idx, p in enumerate(pts)]
                ax.plot(x_vals, y_pred, color="#2563eb", label="Predicted", linewidth=1.5)
                ax.fill_between(x_vals, y_low, y_high, color="#94a3b8", alpha=0.3, label="95% Interval")
                ax.set_xlabel("Held-out observation", fontsize=8)
                ax.set_ylabel("Predicted value", fontsize=8)
        elif chart_type in {"roc_curve", "pr_curve", "calibration"}:
            curve = visualization.get("data", visualization)
            if not isinstance(curve, dict):
                curve = {}
            if chart_type == "roc_curve":
                ax.plot(curve.get("fpr", []), curve.get("tpr", []), label=f"ROC AUC {curve.get('auc', '')}")
                ax.plot([0, 1], [0, 1], "--", color="#94a3b8", label="Baseline")
                ax.set_xlabel("False positive rate", fontsize=8)
                ax.set_ylabel("True positive rate", fontsize=8)
            elif chart_type == "pr_curve":
                ax.plot(curve.get("recall", []), curve.get("precision", []), label=f"Average precision {curve.get('avg_precision', '')}")
                ax.set_xlabel("Recall", fontsize=8)
                ax.set_ylabel("Precision", fontsize=8)
            else:
                ax.plot(curve.get("mean_predicted", []), curve.get("fraction_positive", []), marker="o", label="Observed calibration")
                ax.plot([0, 1], [0, 1], "--", color="#94a3b8", label="Ideal")
                ax.set_xlabel("Mean predicted probability", fontsize=8)
                ax.set_ylabel("Observed positive rate", fontsize=8)
        else:
            raw_pts = visualization.get("data", visualization)
            points = raw_pts.get("points", data) if isinstance(raw_pts, dict) else data
            if not isinstance(points, list):
                points = []
            if points:
                first = points[0] if isinstance(points[0], dict) else {}
                x_key = "date" if "date" in first else ("period" if "period" in first else "index")
                y_key = "value" if "value" in first else next((k for k in first.keys() if k != x_key), "value")
                metric_name = visualization.get("metric") or visualization.get("title") or "Value"
                ax.plot([item.get(x_key, index + 1) if isinstance(item, dict) else index + 1 for index, item in enumerate(points)],
                        [float(item.get(y_key, 0)) if isinstance(item, dict) else 0 for item in points],
                        color=color, label=metric_name)
                ax.set_xlabel(visualization.get("x_axis", x_key), fontsize=8)
                ax.set_ylabel(visualization.get("y_axis", y_key), fontsize=8)
        handles, leg_labels = ax.get_legend_handles_labels()
        valid_labels = [lbl for lbl in leg_labels if lbl and not lbl.startswith("_")]
        if valid_labels:
            ax.legend(loc="upper left", frameon=False, fontsize=8)
        ax.tick_params(axis="x", rotation=35, labelsize=8)
    else:
        if isinstance(data, dict):
            if "allocations" in data and isinstance(data["allocations"], list):
                data = data["allocations"]
            elif "rows" in data and isinstance(data["rows"], list):
                data = data["rows"]
            elif "features" in data and isinstance(data["features"], list):
                data = data["features"]
            elif "items" in data and isinstance(data["items"], list):
                data = data["items"]
            else:
                data = [{"label": str(k), "value": v} for k, v in data.items()]
        elif not isinstance(data, list):
            data = []

        data = [_normalize_item(i) for i in data]
        if not data:
            plt.close(fig)
            return None

        labels = [_label(item) for item in data]
        def numeric_value(item: Dict[str, Any]) -> float:
            value = item.get("value")
            if value is None:
                value = item.get("importance")
            if value is None:
                value = item.get("weighted_score")
            if value is None:
                value = item.get("recommended_budget_share_pct")
            if value is None:
                value = item.get("mean", 0)
            try:
                return float(value or 0)
            except (ValueError, TypeError):
                return 0.0

        values = [numeric_value(item) for item in data]
        positions = np.arange(len(labels))
        ax.barh(positions, values, color=color)
        ax.set_yticks(positions, [label if len(label) <= 28 else f"{label[:25]}..." for label in labels], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel(visualization.get("metric", "Calculated value"), fontsize=8)

    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#0f172a", pad=16)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout(pad=2.0)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output_path


def unavailable_text() -> str:
    return _MISSING
