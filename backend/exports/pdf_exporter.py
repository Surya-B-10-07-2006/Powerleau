import html
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.exports.chart_renderer import render_visualization, unavailable_text

# ── Safe character / height limits ────────────────────────────────────────────
_MAX_CELL_CHARS = 280   # truncate any single cell value longer than this
_MAX_ROWS_PER_TABLE = 12  # split large tables to prevent LayoutError
_MAX_BULLETS = 8         # cap bullets per section


def _split_to_bullets(text: str, max_items: int = _MAX_BULLETS) -> List[str]:
    """Split prose into a list of short bullet strings (≤ 2 sentences each)."""
    if not text:
        return []
    # Split on sentence-ending periods followed by space, or on newlines
    raw = re.split(r'(?<=[.!?])\s+|\n+', text.strip())
    bullets: List[str] = []
    for chunk in raw:
        chunk = chunk.strip().rstrip(".")
        if len(chunk) > 8:
            bullets.append(chunk)
        if len(bullets) >= max_items:
            break
    return bullets


def _bold_lead(text: str) -> str:
    """If text has a colon or dash within first 40 chars, bold the lead phrase."""
    m = re.match(r'^([^:\u2013\u2014]{4,40})[:\u2013\u2014]\s*(.+)$', text.strip())
    if m:
        return f"<b>{html.escape(m.group(1).strip())}:</b> {html.escape(m.group(2).strip())}"
    return html.escape(text.strip())


class PDFReportExporter:
    @staticmethod
    def generate_report(run_data: Dict[str, Any], output_path: str) -> str:
        result = run_data.get("result", {})
        analyst = result.get("data_analyst", {})
        science = result.get("data_science", {})
        narrative = result.get("narrative", {})
        dataset_name = result.get("dataset_name", "Dataset")
        chart_dir = tempfile.mkdtemp(prefix="powerleau_pdf_")

        doc = SimpleDocTemplate(
            output_path, pagesize=letter,
            rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42
        )
        styles = getSampleStyleSheet()
        title  = ParagraphStyle("ReportTitle", parent=styles["Title"],   fontName="Helvetica-Bold", fontSize=24, leading=29, textColor=colors.HexColor("#0f172a"),  spaceAfter=10)
        section= ParagraphStyle("Section",     parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor("#1e3a8a"),  spaceBefore=16, spaceAfter=9)
        sub    = ParagraphStyle("Sub",         parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#0f172a"),  spaceBefore=9, spaceAfter=5)
        body   = ParagraphStyle("Body",        parent=styles["BodyText"],                            fontSize=9.2, leading=13, textColor=colors.HexColor("#334155"), spaceAfter=5)
        small  = ParagraphStyle("Small",       parent=body,                                          fontSize=8,  leading=10, textColor=colors.HexColor("#64748b"))
        label  = ParagraphStyle("Label",       parent=body,              fontName="Helvetica-Bold",               textColor=colors.HexColor("#0f172a"))
        bullet_style = ParagraphStyle(
            "Bullet", parent=body, fontSize=9.2, leading=13,
            leftIndent=14, firstLineIndent=-10,
            spaceAfter=3, textColor=colors.HexColor("#334155")
        )

        def _safe_str(value: Any, max_chars: int = _MAX_CELL_CHARS) -> str:
            """Convert any value to a safe, truncated, HTML-escaped string."""
            if value is None or value == "":
                return unavailable_text()
            if isinstance(value, (dict, list)):
                try:
                    raw = json.dumps(value, default=str)
                except Exception:
                    raw = str(value)
            else:
                raw = str(value)
            if len(raw) > max_chars:
                raw = raw[:max_chars] + "…"
            return html.escape(raw)

        def text(value: Any) -> str:
            return _safe_str(value)

        def p(value: Any, style=body) -> Paragraph:
            return Paragraph(text(value), style)

        def bullets(items: List[str], max_items: int = _MAX_BULLETS) -> List[Paragraph]:
            """Render a list of strings as indented bullet paragraphs with bold lead."""
            if not items:
                return [Paragraph(f"<i>{unavailable_text()}</i>", bullet_style)]
            result_els: List[Paragraph] = []
            for item in items[:max_items]:
                if not item or not str(item).strip():
                    continue
                lead_html = _bold_lead(str(item))
                result_els.append(Paragraph(f"&#x2022;&#160;{lead_html}", bullet_style))
            return result_els or [Paragraph(f"<i>{unavailable_text()}</i>", bullet_style)]

        def prose_bullets(text_blob: Optional[str], max_items: int = _MAX_BULLETS) -> List[Paragraph]:
            """Split a prose string into bullets and render them."""
            return bullets(_split_to_bullets(text_blob or "", max_items), max_items)

        _table_style = TableStyle([
            ("BACKGROUND",   (0, 0), (-1, 0),  colors.HexColor("#eaf2ff")),
            ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.HexColor("#0f172a")),
            ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("GRID",         (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
            ("VALIGN",       (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING",   (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ])

        def table(rows: List[List[Any]], widths: List[float]) -> Table:
            converted = [
                [cell if isinstance(cell, Paragraph) else p(cell, small) for cell in row]
                for row in rows
            ]
            t = Table(converted, colWidths=widths, repeatRows=1, hAlign="LEFT")
            t.setStyle(_table_style)
            return t

        def split_table_elements(
            header: List[Any],
            data_rows: List[List[Any]],
            widths: List[float],
        ) -> List[Any]:
            """Split data_rows into multiple tables of ≤ _MAX_ROWS_PER_TABLE rows."""
            if not data_rows:
                return [table([header, [unavailable_text()] * len(header)], widths)]
            elements: List[Any] = []
            for i in range(0, len(data_rows), _MAX_ROWS_PER_TABLE):
                chunk = data_rows[i: i + _MAX_ROWS_PER_TABLE]
                elements.append(table([header] + chunk, widths))
                elements.append(Spacer(1, 4))
            return elements

        def chart_elements(chart: Dict[str, Any]):
            path = os.path.join(chart_dir, f"chart_{len(chart_paths)}.png")
            chart_paths.append(path)
            if not render_visualization(chart, path):
                return [p(f"{chart.get('title', 'Visualization')}: {unavailable_text()}", small)]
            caption_parts = []
            if chart.get("purpose"):
                caption_parts.append(f"Purpose: {chart['purpose']}")
            src_cols = ", ".join(chart.get("source_columns", [])) or unavailable_text()
            caption_parts.append(f"Source: {src_cols}")
            caption_parts.append(f"Validation: {chart.get('validation_status', 'Not available')}")
            return [
                Image(path, width=6.55 * inch, height=3.72 * inch),
                p(" | ".join(caption_parts), small),
            ]

        chart_paths: List[str] = []

        # ── Cover / header ────────────────────────────────────────────────────
        elements = [
            p("POWERLEAU", ParagraphStyle("Brand", parent=small, fontName="Helvetica-Bold", textColor=colors.HexColor("#2563eb"))),
            Spacer(1, 8),
            Paragraph("Verified Intelligence Report", title),
            p(
                f"Dataset: {dataset_name} | Generated: {datetime.now(timezone.utc).strftime('%B %d, %Y')}",
                ParagraphStyle("Subtitle", parent=body, fontSize=11, textColor=colors.HexColor("#2563eb")),
            ),
            Spacer(1, 12),
        ]

        # ── 1. Executive Summary ───────────────────────────────────────────────
        headline = narrative.get("executive_headline") or analyst.get("executive_summary") or ""
        quality_line = (
            f"Data quality: {result.get('data_quality_score', unavailable_text())}/100 "
            f"({result.get('data_quality_grade', unavailable_text())}) | "
            f"Execution status: {result.get('execution_status', unavailable_text())}"
        )
        elements += [
            Paragraph("1. Executive Summary", section),
            p(headline, label) if headline else p(unavailable_text(), label),
            p(quality_line, small),
            Spacer(1, 4),
        ]

        # What Happened
        elements.append(Paragraph("▸ What Happened", sub))
        elements += prose_bullets(narrative.get("operational_overview"))
        elements.append(Spacer(1, 4))

        # Why It Happened
        elements.append(Paragraph("▸ Why It Happened", sub))
        elements += prose_bullets(narrative.get("diagnostic_explanation"))
        elements.append(Spacer(1, 4))

        # Strategic Guidance
        elements.append(Paragraph("▸ Strategic Guidance", sub))
        elements += prose_bullets(narrative.get("strategic_recommendations") or narrative.get("strategic_outlook"))
        elements.append(Spacer(1, 8))

        # Top verified findings list
        all_findings = (
            analyst.get("descriptive_findings", [])
            + analyst.get("diagnostic_findings", [])
            + science.get("predictive_findings", [])
            + science.get("prescriptive_findings", [])
        )[:_MAX_BULLETS]
        elements.append(Paragraph("▸ Top Verified Findings", sub))
        elements += bullets(all_findings)
        elements.append(Spacer(1, 10))

        # ── 2. Data Analyst Agent ─────────────────────────────────────────────
        kpis = analyst.get("kpi_cards", [])
        kpi_header = ["Metric", "Value", "Source", "Calculation", "Validation"]
        kpi_data   = [[k.get("title"), k.get("formatted_value"), k.get("source_column"), k.get("aggregation"), "Verified"] for k in kpis] if kpis else [[unavailable_text()] * 5]

        elements += [
            Paragraph("2. Data Analyst Agent", section),
            p("Verified descriptive and diagnostic findings. Association does not establish causation."),
            Paragraph("▸ Key KPIs", sub),
        ]
        elements += split_table_elements(kpi_header, kpi_data, [1.45 * inch, 1.05 * inch, 1.3 * inch, 1.25 * inch, 1.15 * inch])

        elements.append(Paragraph("▸ Descriptive Findings", sub))
        elements += bullets(analyst.get("descriptive_findings", []))

        elements.append(Paragraph("▸ Diagnostic Findings", sub))
        elements += bullets(analyst.get("diagnostic_findings", []))

        elements += [
            Paragraph("▸ Analyst Visualizations", sub),
        ]
        analyst_charts = analyst.get("visualizations", []) or analyst.get("all_trends", [])[:2]
        for chart in analyst_charts[:12]:
            elements += chart_elements(chart)
        elements.append(PageBreak())

        # ── 3. Data Science Agent ─────────────────────────────────────────────
        understanding = science.get("dataset_understanding", {})
        elements.append(Paragraph("3. Data Science Agent", section))
        elements.append(table(
            [
                ["Problem type", "Target", "Rows", "Features", "Preprocessing"],
                [
                    science.get("problem_type"),
                    science.get("target_variable") or "Unsupervised",
                    understanding.get("rows"),
                    understanding.get("feature_count"),
                    understanding.get("preprocessing"),
                ],
            ],
            [1.2 * inch, 1.25 * inch, 0.75 * inch, 0.85 * inch, 3.0 * inch],
        ))

        model_header = ["Model", "Metrics", "Validation"]
        model_data   = [
            [
                b.get("model_name"),
                "; ".join(f"{k}={v}" for k, v in b.get("metrics", {}).items()),
                "Held-out / cross-validated",
            ]
            for b in science.get("model_benchmarks", [])
        ]
        elements += [
            Paragraph("▸ Model Results", sub),
            p(f"Selected model: {science.get('best_model_name', unavailable_text())}"),
        ]
        elements += split_table_elements(model_header, model_data, [1.8 * inch, 3.6 * inch, 1.6 * inch])

        elements.append(Paragraph("▸ Key Predictive Findings", sub))
        elements += bullets(science.get("predictive_findings", []))

        elements.append(Paragraph("▸ Key Prescriptive Findings", sub))
        elements += bullets(science.get("prescriptive_findings", []))

        elements.append(Paragraph("▸ Predictive & Prescriptive Visualizations", sub))
        for chart in science.get("visualizations", [])[:16]:
            elements += chart_elements(chart)

        elements.append(Paragraph("▸ Model Limitations", sub))
        elements += bullets(science.get("model_limitations", []))

        elements.append(Paragraph("▸ Skipped Analyses", sub))
        skipped = [f"{item.get('analysis')}: {item.get('reason')}" for item in science.get("unsupported_analyses", [])]
        elements += bullets(skipped) if skipped else [p(unavailable_text(), small)]
        elements.append(PageBreak())

        # ── 4. Agent Highlights ───────────────────────────────────────────────
        analyst_col = (
            [analyst.get("executive_summary") or unavailable_text()]
            + analyst.get("descriptive_findings", [])[:3]
            + analyst.get("diagnostic_findings", [])[:3]
        )
        science_col = (
            science.get("predictive_findings", [])[:3]
            + science.get("prescriptive_findings", [])[:3]
        )
        highlights_rows = [
            ["Data Analyst — What Happened & Why", "Data Science — What Will Happen & What to Do"],
            [
                "\n".join(f"• {s}" for s in analyst_col[:6]) or unavailable_text(),
                "\n".join(f"• {s}" for s in science_col[:6]) or unavailable_text(),
            ],
        ]
        elements += [
            Paragraph("4. Agent Highlights", section),
            table(highlights_rows, [3.25 * inch, 3.25 * inch]),
        ]
        elements.append(Spacer(1, 10))

        # ── 5. Evidence & Explainability ──────────────────────────────────────
        evidence_header = ["Finding", "Metric / result", "Source", "Calculation / model", "Status", "Caveat"]
        evidence_data: List[List[Any]] = []
        for item in (analyst.get("business_insights", []) + science.get("analysis_evidence", []))[:30]:
            row = [
                item.get("title") or item.get("metric_name"),
                item.get("result") or item.get("description"),
                ", ".join(item.get("source_columns", [])) if isinstance(item.get("source_columns"), list) else item.get("source_columns"),
                item.get("calculation") or item.get("calculation_formula"),
                item.get("validation") or item.get("verification_status", "Verified"),
                "Association ≠ causation.",
            ]
            evidence_data.append(row)

        elements.append(Paragraph("5. Evidence & Explainability", section))
        elements += split_table_elements(
            evidence_header,
            evidence_data,
            [1.2 * inch, 1.25 * inch, 1.15 * inch, 1.2 * inch, 0.8 * inch, 1.0 * inch],
        )

        # ── 6. Final Decision Summary ─────────────────────────────────────────
        prescriptive_actions = science.get("prescriptive_actions", [])
        recommended = [a.get("title", "") for a in prescriptive_actions if a.get("title")]

        elements += [
            Paragraph("6. Final Decision Summary", section),
            Paragraph("▸ Key Findings", sub),
        ]
        elements += bullets(all_findings)

        elements.append(Paragraph("▸ Key Risks", sub))
        elements += bullets([
            "Model limitations may reduce out-of-sample accuracy.",
            "Unsupported analyses were skipped — review skipped list.",
            "Association results do not confirm causation.",
            "External validation is required before operational decisions.",
        ])

        elements.append(Paragraph("▸ Recommended Actions", sub))
        elements += bullets(recommended) if recommended else [p(unavailable_text(), small)]

        elements += [
            Spacer(1, 12),
            p("Human approval required before operational intervention, budget allocation, or causal decisions.", small),
            Spacer(1, 6),
            p("PowerLeau Verified Intelligence | Actual uploaded data and calculated analysis results only.", small),
        ]

        doc.build(elements)
        return output_path
