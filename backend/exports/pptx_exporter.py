import os
import re
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from backend.exports.chart_renderer import render_visualization, unavailable_text

# ── Color palette ─────────────────────────────────────────────────────────────
_DARK   = RGBColor(15, 23, 42)
_BLUE   = RGBColor(37, 99, 235)
_MUTED  = RGBColor(100, 116, 139)
_GREEN  = RGBColor(5, 150, 105)
_AMBER  = RGBColor(180, 100, 0)
_INDIGO = RGBColor(79, 70, 229)
_MAX_BULLETS = 7


def _split_to_bullets(text: str, max_items: int = _MAX_BULLETS) -> List[str]:
    """Split prose text into ≤ max_items short bullet strings."""
    if not text:
        return []
    raw = re.split(r'(?<=[.!?])\s+|\n+', text.strip())
    bullets: List[str] = []
    for chunk in raw:
        chunk = chunk.strip().rstrip(".")
        if len(chunk) > 8:
            bullets.append(chunk)
        if len(bullets) >= max_items:
            break
    return bullets


def _bold_lead(text: str) -> Tuple[Optional[str], str]:
    """Return (bold_prefix, rest) split on first colon/dash within 40 chars."""
    m = re.match(r'^([^:\u2013\u2014]{4,40})[:\u2013\u2014]\s*(.+)$', text.strip())
    if m:
        return m.group(1).strip() + ":", m.group(2).strip()
    return None, text.strip()


class PPTXReportExporter:
    @staticmethod
    def generate_presentation(run_data: Dict[str, Any], output_path: str) -> str:
        result = run_data.get("result", {})
        analyst = result.get("data_analyst", {})
        science = result.get("data_science", {})
        narrative = result.get("narrative", {})
        dataset_name = result.get("dataset_name", "Dataset")
        chart_dir = tempfile.mkdtemp(prefix="powerleau_pptx_")

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        blank = prs.slide_layouts[6]

        def _add_run(para, text: str, bold: bool = False, size: int = 11, color: RGBColor = _DARK):
            run = para.add_run()
            run.text = text
            run.font.bold = bold
            run.font.size = Pt(size)
            run.font.color.rgb = color

        def add_box(slide, left, top, width, height, value, size=14, color=_DARK, bold=False, align=PP_ALIGN.LEFT):
            shape = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
            frame = shape.text_frame
            frame.clear()
            frame.word_wrap = True
            frame.margin_left = Inches(0.08)
            frame.margin_right = Inches(0.08)
            frame.margin_top = Inches(0.05)
            frame.margin_bottom = Inches(0.05)
            paragraph = frame.paragraphs[0]
            paragraph.text = str(value if value not in (None, "") else unavailable_text())
            paragraph.alignment = align
            paragraph.font.size = Pt(size)
            paragraph.font.color.rgb = color
            paragraph.font.bold = bold
            return shape

        def header(slide, title, subtitle=""):
            add_box(slide, 0.65, 0.35, 12.0, 0.55, title, 24, _DARK, True)
            add_box(slide, 0.68, 0.95, 11.8, 0.35, subtitle, 10, _BLUE)

        def slide(title, subtitle=""):
            current = prs.slides.add_slide(blank)
            header(current, title, subtitle)
            return current

        def structured_bullet_block(
            slide_obj,
            left: float, top: float, width: float, height: float,
            heading: str,
            items: List[str],
            heading_color: RGBColor = _BLUE,
            body_size: int = 10,
        ):
            """Render a heading + numbered/bulleted items with bold lead phrases."""
            add_box(slide_obj, left, top, width, 0.32, heading, 13, heading_color, True)
            if not items:
                add_box(slide_obj, left, top + 0.38, width, height - 0.38, unavailable_text(), body_size, _MUTED)
                return
            shape = slide_obj.shapes.add_textbox(
                Inches(left), Inches(top + 0.38), Inches(width), Inches(height - 0.38)
            )
            frame = shape.text_frame
            frame.clear()
            frame.word_wrap = True
            frame.margin_left = Inches(0.06)
            frame.margin_right = Inches(0.06)
            frame.margin_top = Inches(0.04)
            frame.margin_bottom = Inches(0.04)

            for i, item in enumerate(items[:_MAX_BULLETS]):
                para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                para.space_before = Pt(3)
                bold_part, rest = _bold_lead(str(item))
                # Bullet marker
                _add_run(para, f"{i+1}. ", bold=True, size=body_size, color=heading_color)
                if bold_part:
                    _add_run(para, bold_part + " ", bold=True, size=body_size, color=_DARK)
                _add_run(para, rest, bold=False, size=body_size, color=_DARK)

        def bullet_block(slide_obj, left, top, width, height, heading, values):
            """Legacy-compatible simple bullet block (plain text list)."""
            structured_bullet_block(slide_obj, left, top, width, height, heading, values)

        def add_chart_slide(chart: Dict[str, Any], section_name: str):
            path = os.path.join(chart_dir, f"chart_{len(prs.slides)}.png")
            if not render_visualization(chart, path):
                current = slide(f"{section_name}: {chart.get('title', 'Visualization')}", unavailable_text())
                add_box(current, 1.0, 2.5, 11.0, 1.0, unavailable_text(), 18, _MUTED, False, PP_ALIGN.CENTER)
                return
            current = slide(f"{section_name}: {chart.get('title', 'Verified visualization')}", chart.get("purpose", unavailable_text()))
            current.shapes.add_picture(path, Inches(0.8), Inches(1.45), width=Inches(11.75), height=Inches(5.05))
            src_cols = ', '.join(chart.get('source_columns', [])) or unavailable_text()
            add_box(current, 0.9, 6.65, 8.8, 0.35,
                    f"Source: {src_cols} | Validation: {chart.get('validation_status', 'Not available')}",
                    9, _MUTED)
            if chart.get("evidence_id"):
                add_box(current, 9.7, 6.65, 2.6, 0.35, f"Evidence: {chart['evidence_id']}", 9, _BLUE, True, PP_ALIGN.RIGHT)

        # ── Cover slide ───────────────────────────────────────────────────────
        cover = prs.slides.add_slide(blank)
        add_box(cover, 1.0, 1.7, 11.2, 0.5, "POWERLEAU", 16, _BLUE, True)
        add_box(cover, 1.0, 2.35, 11.2, 1.1, "Verified Intelligence Report", 36, _DARK, True)
        add_box(cover, 1.0, 3.65, 10.5, 0.6, f"Dataset: {dataset_name}", 18, _MUTED)
        add_box(cover, 1.0, 4.3, 10.5, 0.5,
                f"Generated: {datetime.now(timezone.utc).strftime('%B %d, %Y')} | Status: {result.get('execution_status', unavailable_text())}",
                13, _MUTED)

        # ── Slide 2: Executive Summary ────────────────────────────────────────
        executive = slide("1. Executive Intelligence Synthesis", "Verified cross-agent analysis of the uploaded dataset")
        headline = narrative.get("executive_headline") or analyst.get("executive_summary") or unavailable_text()
        add_box(executive, 0.9, 1.45, 11.5, 0.6, headline, 16, _DARK, True)

        what_bullets = _split_to_bullets(narrative.get("operational_overview", ""), 4)
        why_bullets  = _split_to_bullets(narrative.get("diagnostic_explanation", ""), 4)
        how_bullets  = _split_to_bullets(narrative.get("strategic_recommendations") or narrative.get("strategic_outlook", ""), 4)

        structured_bullet_block(executive, 0.9, 2.25, 3.8, 2.8, "What Happened", what_bullets, _BLUE)
        structured_bullet_block(executive, 4.9, 2.25, 3.8, 2.8, "Why It Happened", why_bullets, _AMBER)
        structured_bullet_block(executive, 8.9, 2.25, 3.5, 2.8, "Strategic Guidance", how_bullets, _GREEN)

        add_box(executive, 0.9, 5.25, 11.4, 0.35,
                f"Data quality: {result.get('data_quality_score', '—')}/100 (Grade {result.get('data_quality_grade', '—')}) | "
                f"Association does not automatically establish causation.",
                9, _MUTED)

        # ── Slide 3: Executive Findings ───────────────────────────────────────
        all_findings = (
            analyst.get("descriptive_findings", [])[:2]
            + analyst.get("diagnostic_findings", [])[:2]
            + science.get("predictive_findings", [])[:2]
            + science.get("prescriptive_findings", [])[:1]
        )
        findings_slide = slide("2. Top Verified Findings", "Most important intelligence from both agents")
        structured_bullet_block(findings_slide, 0.9, 1.4, 11.4, 5.1, "Key Findings (Descriptive · Diagnostic · Predictive · Prescriptive)", all_findings, _BLUE, 11)

        # ── Slide 4: Data Analyst Agent ───────────────────────────────────────
        analyst_overview = slide("3. Data Analyst Agent", "What happened, why it happened, and evidence-backed actions")
        structured_bullet_block(analyst_overview, 0.9, 1.5, 5.8, 2.2, "Descriptive Findings", analyst.get("descriptive_findings", []), _BLUE)
        structured_bullet_block(analyst_overview, 6.8, 1.5, 5.5, 2.2, "Diagnostic Findings", analyst.get("diagnostic_findings", []), _AMBER)

        kpis = analyst.get("kpi_cards", [])
        kpi_lines = [f"{k.get('title')}: {k.get('formatted_value')} | {k.get('aggregation')}" for k in kpis[:5]]
        structured_bullet_block(analyst_overview, 0.9, 3.9, 11.4, 2.2, "Key KPIs (Verified)", kpi_lines, _INDIGO)
        add_box(analyst_overview, 0.9, 6.25, 11.4, 0.35,
                "Analyst conclusion: association is evidence for investigation, not proof of causal effect.", 9, _MUTED)
        for chart in analyst.get("visualizations", []):
            add_chart_slide(chart, "Data Analyst")

        # ── Slide 5: Data Science Agent ───────────────────────────────────────
        science_overview = slide("4. Data Science Agent", "Predictive, diagnostic, and prescriptive intelligence")
        understanding = science.get("dataset_understanding", {})
        model_info = (
            f"Problem type: {science.get('problem_type', '—')}\n"
            f"Target: {science.get('target_variable') or 'Unsupervised'}\n"
            f"Rows: {understanding.get('rows', '—')} | Features: {understanding.get('feature_count', '—')}\n"
            f"Best model: {science.get('best_model_name', '—')}"
        )
        add_box(science_overview, 0.9, 1.45, 5.6, 1.5, model_info, 12, _DARK)
        metrics = science.get("evaluation_metrics", {})
        metrics_text = "\n".join(f"{k.upper()}: {v}" for k, v in metrics.items()) or unavailable_text()
        add_box(science_overview, 6.8, 1.45, 5.5, 1.5, metrics_text, 12, _DARK)

        structured_bullet_block(science_overview, 0.9, 3.15, 5.6, 2.65, "Key Predictive Findings", science.get("predictive_findings", []), _INDIGO)
        structured_bullet_block(science_overview, 6.8, 3.15, 5.5, 2.65, "Key Prescriptive Findings", science.get("prescriptive_findings", []), _GREEN)
        add_box(science_overview, 0.9, 6.25, 11.4, 0.35,
                "Model limitations: " + ("; ".join(science.get("model_limitations", [])) or unavailable_text()), 9, _MUTED)
        for chart in science.get("visualizations", []):
            add_chart_slide(chart, "Data Science")

        # ── Slide 6: Agent Highlights ─────────────────────────────────────────
        highlights = slide("5. Agent Highlights", "Side-by-side decision view")
        analyst_bullets = [
            analyst.get("executive_summary") or unavailable_text(),
        ] + analyst.get("descriptive_findings", [])[:2] + analyst.get("diagnostic_findings", [])[:2]
        science_bullets = (
            science.get("predictive_findings", [])[:3]
            + science.get("prescriptive_findings", [])[:3]
        )
        structured_bullet_block(highlights, 0.9, 1.45, 5.6, 4.8, "Data Analyst: What Happened / Why / What to Do", analyst_bullets, _BLUE)
        structured_bullet_block(highlights, 6.8, 1.45, 5.5, 4.8, "Data Science: What Will Happen / Model Action", science_bullets, _INDIGO)

        # ── Slide 7: Evidence & Explainability ────────────────────────────────
        evidence_slide = slide("6. Evidence & Explainability", "Findings linked to measured source evidence")
        evidence_items = analyst.get("business_insights", []) + science.get("analysis_evidence", [])
        evidence_lines = []
        for item in evidence_items[:_MAX_BULLETS]:
            title = item.get("title") or item.get("metric_name") or "Finding"
            result_val = item.get("result") or item.get("description") or "—"
            src = ", ".join(item.get("source_columns", [])) if isinstance(item.get("source_columns"), list) else (item.get("source_columns") or "—")
            validation = item.get("validation") or item.get("verification_status", "Verified")
            evidence_lines.append(f"{title}: {result_val} | Source: {src} | {validation}")
        structured_bullet_block(evidence_slide, 0.9, 1.45, 11.4, 5.2, "Finding → Metric → Source → Validation", evidence_lines, _BLUE, 10)

        # ── Slide 8: Final Decision Summary ───────────────────────────────────
        final_slide = slide("7. Final Decision Summary", "Decision-oriented close")
        prescriptive_actions = science.get("prescriptive_actions", [])
        action_bullets = [a.get("title", "") for a in prescriptive_actions if a.get("title")][:_MAX_BULLETS]

        findings_for_summary = all_findings[:4]
        risk_bullets = [
            "Model limitations may reduce out-of-sample accuracy.",
            "Unsupported analyses were skipped — review the skipped-analysis list.",
            "Association results do not confirm causation.",
            "Human approval required before operational intervention or budget allocation.",
        ]
        structured_bullet_block(final_slide, 0.9, 1.45, 5.6, 5.2, "Key Findings & Risks", findings_for_summary + risk_bullets[:2], _BLUE)
        structured_bullet_block(final_slide, 6.8, 1.45, 5.5, 5.2, "Recommended Actions", action_bullets or [unavailable_text()], _GREEN)

        prs.save(output_path)
        return output_path
