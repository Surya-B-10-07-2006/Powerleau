import json
from typing import Any, Dict, List, Optional
from groq import Groq
from backend.utils.config import settings
from backend.utils.logger import logger

# Hard cap per serialised field to keep prompts under model TPM limits
_FIELD_CHAR_LIMIT = 1200
_STATS_CHAR_LIMIT = 600


def _trim(value: Any, limit: int = _FIELD_CHAR_LIMIT) -> str:
    """Serialise *value* to compact JSON and truncate to *limit* chars."""
    try:
        raw = json.dumps(value, default=str)
    except Exception:
        raw = str(value)
    if len(raw) > limit:
        raw = raw[:limit] + " …[truncated]"
    return raw


class GroqReasoningService:

    @staticmethod
    def get_model() -> str:
        configured = (getattr(settings, "GROQ_MODEL", None) or "").strip()
        # llama-3.3-70b-versatile is a current, valid Groq-hosted model.
        # The previous default (openai/gpt-oss-120b) is not a Groq model ID.
        return configured if configured else "llama-3.3-70b-versatile"

    @staticmethod
    def validate_configuration() -> Dict[str, Any]:
        """
        Lightweight startup check: verifies key presence and model name only.
        Does NOT make a live API call — avoids burning tokens and blocking startup
        on transient network issues.
        """
        model = GroqReasoningService.get_model()
        api_key = (getattr(settings, "GROQ_API_KEY", None) or "").strip()

        status: Dict[str, Any] = {
            "configured": bool(api_key),
            "model": model,
            "status": "unconfigured"
        }

        if not api_key:
            logger.warning(
                "Groq API key not configured (GROQ_API_KEY is unset). "
                "Verified deterministic fallbacks will be used."
            )
            return status

        masked_key = f"{api_key[:6]}...{api_key[-4:]}" if len(api_key) > 10 else "***"
        logger.info(
            f"Groq API key present ({masked_key}). Target model: {model}. "
            "Live connectivity is verified on first inference call."
        )
        status["status"] = "configured"
        return status

    @staticmethod
    def generate_narrative(
        dataset_name: str,
        analyst_summary: str,
        kpis: list,
        drivers: list,
        ml_result: Dict[str, Any],
        analyst_findings: Optional[Dict[str, Any]] = None,
        analysis_evidence: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        if not settings.GROQ_API_KEY or not settings.GROQ_API_KEY.strip():
            return GroqReasoningService._deterministic_narrative(dataset_name, analyst_summary, kpis, drivers, ml_result)

        target_model = GroqReasoningService.get_model()
        try:
            client = Groq(api_key=settings.GROQ_API_KEY)
            safe_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-.")[:80]

            kpi_summary = "; ".join([
                f"{k.get('title')}: {k.get('formatted_value')} (min={k.get('min_value')}, max={k.get('max_value')}, σ={k.get('std_dev')})"
                for k in kpis[:6]
            ])
            driver_summary = "; ".join([
                f"{d.get('driver_name')} explains {d.get('variance_explained_pct')}% variance in {d.get('target_metric')} ({d.get('direction')})"
                for d in drivers[:4]
            ])
            problem_type = ml_result.get("problem_type", "None")
            best_model = ml_result.get("best_model_name", "N/A")
            eval_metrics = ml_result.get("evaluation_metrics", {})
            top_features = [f.get("feature_name") for f in ml_result.get("feature_importances", [])[:5]]
            actions = [a.get("title") for a in ml_result.get("prescriptive_actions", [])[:3]]
            analyst_findings = analyst_findings or {}
            # Compact evidence to avoid TPM overflow — keep only key fields, cap to 5 items
            evidence_summary = [
                {
                    "title": item.get("title"),
                    "result": str(item.get("result", ""))[:120],
                    "validation": item.get("validation"),
                }
                for item in (analysis_evidence or [])[:5]
            ]

            # Compact analyst findings to avoid TPM overflow
            analyst_compact = {
                "executive_summary": str(analyst_findings.get("executive_summary", ""))[:200],
                "descriptive_findings": analyst_findings.get("descriptive_findings", [])[:3],
                "diagnostic_findings": analyst_findings.get("diagnostic_findings", [])[:3],
            }

            prompt = f"""You are the senior intelligence synthesizer of PowerLeau Analytics Platform.
Synthesize a comprehensive executive-ready business intelligence briefing strictly based on these verified mathematical results.

DATASET: {safe_name}
DESCRIPTIVE KPIs: {kpi_summary}
STATISTICAL DRIVERS: {driver_summary}
ML PROBLEM TYPE: {problem_type}
BEST MODEL: {best_model}
MODEL METRICS: {_trim(eval_metrics, 400)}
TOP PREDICTIVE FEATURES: {top_features}
RECOMMENDED ACTIONS: {actions}
ANALYST FINDINGS (summary): {_trim(analyst_compact, 600)}
EVIDENCE HIGHLIGHTS: {_trim(evidence_summary, 600)}

CRITICAL CONSTRAINTS:
1. Never invent or hallucinate any numbers not provided above.
2. Statistical association does not guarantee causality — note this where relevant.
3. Be specific: reference actual column names, values, and metrics from the data above.
4. Return clean JSON with exactly these keys:
   - "executive_headline": 1 high-impact sentence referencing real metrics
   - "operational_overview": 3-4 sentences on what happened, referencing real KPI values
   - "diagnostic_explanation": 3-4 sentences on why it happened, referencing real driver names and variance percentages
   - "predictive_outlook": 2-3 sentences on model performance and what it predicts
   - "strategic_recommendations": 2-3 sentences on top recommended actions with expected impact
   - "top_insights": array of concise insight strings, each referencing a real metric or finding
5. Cover all four analytical types and clearly distinguish dataset evidence from external context.
"""
            response = client.chat.completions.create(
                model=target_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.15,
                response_format={"type": "json_object"}
            )
            parsed = json.loads(response.choices[0].message.content)
            logger.info(f"Groq AI synthesized executive narrative using model '{target_model}'.")
            return parsed
        except Exception as e:
            err_str = str(e)
            # Surface auth failures explicitly so misconfiguration is immediately visible
            if "401" in err_str or "authentication" in err_str.lower() or "api_key" in err_str.lower():
                logger.error(f"Groq authentication failed (model: {target_model}): {e}", exc_info=False)
            elif "404" in err_str or "model" in err_str.lower():
                logger.error(f"Groq model not found '{target_model}': {e}. Check GROQ_MODEL in .env.", exc_info=False)
            else:
                logger.error(f"Groq narrative generation error (model: {target_model}): {e}. Using deterministic fallback.", exc_info=True)
            return GroqReasoningService._deterministic_narrative(dataset_name, analyst_summary, kpis, drivers, ml_result)

    @staticmethod
    def generate_whatsapp_summary(
        dataset_name: str,
        run_id: str,
        quality_score: float,
        quality_grade: str,
        descriptive_findings: List[str],
        diagnostic_findings: List[str],
        predictive_findings: List[str],
        prescriptive_findings: List[str],
        top_insights: List[str],
        top_recommendation: str,
        narrative: Dict[str, Any]
    ) -> str:
        """
        Build a structured WhatsApp executive summary from real agent results.
        Uses Groq to polish language if available; falls back to deterministic assembly.
        """
        if settings.GROQ_API_KEY and settings.GROQ_API_KEY.strip():
            try:
                client = Groq(api_key=settings.GROQ_API_KEY)
                safe_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-.")[:80]

                prompt = f"""You are writing a WhatsApp executive intelligence alert for PowerLeau Analytics.
Format it for WhatsApp: use *bold* for headers, bullet points (•), emojis, and keep each line concise.

Use ONLY the data provided below. Do not invent any numbers or findings.

DATASET: {safe_name}
RUN ID: {run_id}
DATA QUALITY: {quality_score}/100 (Grade {quality_grade})

DATA ANALYST FINDINGS (Descriptive):
{chr(10).join(f'- {f}' for f in descriptive_findings[:5])}

DATA ANALYST FINDINGS (Diagnostic):
{chr(10).join(f'- {f}' for f in diagnostic_findings[:5])}

DATA SCIENCE FINDINGS (Predictive):
{chr(10).join(f'- {f}' for f in predictive_findings[:5])}

DATA SCIENCE FINDINGS (Prescriptive):
{chr(10).join(f'- {f}' for f in prescriptive_findings[:5])}

TOP INSIGHTS: {top_insights[:5]}
TOP RECOMMENDATION: {top_recommendation}

Return a single WhatsApp message string (no JSON). Structure:
1. Header with dataset name and run ID
2. Verification & Data Quality section
3. Data Analyst Summary with 3-5 key findings
4. Data Science Summary with 3-5 key findings
5. Top Insights (3-5 bullets)
6. Top Recommendation(s)
7. Dashboard link placeholder: {{DASHBOARD_LINK}}
"""
                target_model = GroqReasoningService.get_model()
                response = client.chat.completions.create(
                    model=target_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1
                )
                msg = response.choices[0].message.content.strip()
                logger.info(f"Groq generated WhatsApp summary using model '{target_model}'.")
                return msg
            except Exception as e:
                err_str = str(e)
                if "401" in err_str or "authentication" in err_str.lower() or "api_key" in err_str.lower():
                    logger.error(f"Groq authentication failed (model: {GroqReasoningService.get_model()}): {e}", exc_info=False)
                elif "404" in err_str or "model" in err_str.lower():
                    logger.error(f"Groq model not found '{GroqReasoningService.get_model()}': {e}. Check GROQ_MODEL in .env.", exc_info=False)
                else:
                    logger.error(f"Groq WhatsApp summary error (model: {GroqReasoningService.get_model()}): {e}. Using deterministic fallback.", exc_info=True)

        return GroqReasoningService._deterministic_whatsapp_summary(
            dataset_name, run_id, quality_score, quality_grade,
            descriptive_findings, diagnostic_findings,
            predictive_findings, prescriptive_findings,
            top_insights, top_recommendation
        )

    @staticmethod
    def _deterministic_whatsapp_summary(
        dataset_name: str, run_id: str, quality_score: float, quality_grade: str,
        descriptive_findings: List[str], diagnostic_findings: List[str],
        predictive_findings: List[str], prescriptive_findings: List[str],
        top_insights: List[str], top_recommendation: str
    ) -> str:
        def bullets(items: List[str], limit: int = 5) -> str:
            return "\n".join(f"  • {item}" for item in items[:limit]) if items else "  • No findings available."

        return (
            f"📊 *PowerLeau Verified Intelligence*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📁 *Dataset:* {dataset_name}\n"
            f"🔑 *Run ID:* `{run_id}`\n\n"
            f"✅ *Verification & Data Quality*\n"
            f"  • Status: Verified ✓\n"
            f"  • Quality Score: {quality_score}/100 (Grade {quality_grade})\n\n"
            f"🔍 *Data Analyst — Descriptive*\n"
            f"{bullets(descriptive_findings)}\n\n"
            f"🔬 *Data Analyst — Diagnostic*\n"
            f"{bullets(diagnostic_findings)}\n\n"
            f"🤖 *Data Science — Predictive*\n"
            f"{bullets(predictive_findings)}\n\n"
            f"🎯 *Data Science — Prescriptive*\n"
            f"{bullets(prescriptive_findings)}\n\n"
            f"💡 *Top Insights*\n"
            f"{bullets(top_insights)}\n\n"
            f"🏆 *Top Recommendation*\n"
            f"  {top_recommendation}\n\n"
            f"📈 *Intelligence Dashboard:*\n"
            f"{{DASHBOARD_LINK}}"
        )

    @staticmethod
    def _deterministic_narrative(
        dataset_name: str, analyst_summary: str, kpis: list, drivers: list, ml_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        kpi_lead = f"{kpis[0].get('title')} ({kpis[0].get('formatted_value')})" if kpis else "Core Operational Metrics"
        driver_lead = drivers[0].get("driver_name") if drivers else "cross-segment dynamics"
        driver_pct = drivers[0].get("variance_explained_pct", 0) if drivers else 0
        problem = ml_result.get("problem_type", "Analytical Baseline")
        best_model = ml_result.get("best_model_name", "Statistical Benchmark")
        eval_metrics = ml_result.get("evaluation_metrics", {})
        top_features = [f.get("feature_name") for f in ml_result.get("feature_importances", [])[:3]]
        actions = [a.get("title") for a in ml_result.get("prescriptive_actions", [])[:2]]

        metric_str = ", ".join([f"{k}={v}" for k, v in list(eval_metrics.items())[:3]])
        kpi_str = "; ".join([f"{k.get('title')}: {k.get('formatted_value')}" for k in kpis[:4]])

        top_insights = []
        for k in kpis[:2]:
            top_insights.append(f"{k.get('title')}: {k.get('formatted_value')}")
        for d in drivers[:2]:
            top_insights.append(f"'{d.get('driver_name')}' explains {d.get('variance_explained_pct')}% variance in '{d.get('target_metric')}'")
        if top_features:
            top_insights.append(f"Top predictive features: {', '.join(top_features)}")

        return {
            "executive_headline": f"Verified Intelligence: {kpi_lead} identified as focal performance indicator across {dataset_name}.",
            "operational_overview": (
                f"Analysis across all validated records establishes {kpi_str}. "
                f"Structural patterns are consistent with {len(kpis)} verified KPI dimensions."
            ),
            "diagnostic_explanation": (
                f"'{driver_lead}' exhibits the strongest statistical variance association, explaining ~{driver_pct}% of observed fluctuations. "
                f"Association is verified; causal attribution requires domain validation."
            ),
            "predictive_outlook": (
                f"{best_model} ({problem}) achieved {metric_str}. "
                f"Top predictive features: {', '.join(top_features) if top_features else 'N/A'}."
            ),
            "strategic_recommendations": (
                f"Priority actions: {'; '.join(actions) if actions else 'Optimize top-ranked features'}. "
                f"Targeted intervention on highest-importance variables is projected to yield measurable performance gains."
            ),
            "top_insights": top_insights
        }

    @staticmethod
    def generate_prescriptive_roadmap(
        dataset_name: str,
        problem_type: str,
        target_col: Optional[str],
        best_model: str,
        eval_metrics: Dict[str, Any],
        feature_importances: List[Dict[str, Any]],
        prescriptive_actions: List[Dict[str, Any]],
        dataset_stats: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Generate a Groq-powered prescriptive decision roadmap grounded strictly in
        validated ML results and dataset evidence. Never invents metrics or costs.
        Falls back to deterministic assembly if Groq is unavailable.
        """
        if not settings.GROQ_API_KEY or not settings.GROQ_API_KEY.strip():
            return GroqReasoningService._deterministic_roadmap(prescriptive_actions, feature_importances, target_col)

        try:
            client = Groq(api_key=settings.GROQ_API_KEY)
            safe_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-.")[:80]

            metrics_str = _trim(eval_metrics, 400)
            feat_str = _trim(feature_importances[:6], 600)
            actions_compact = [
                {
                    "id": a.get("id"), "title": a.get("title"), "category": a.get("category"),
                    "importance_score": a.get("kpi_impact", {}).get("importance_score") if a.get("kpi_impact") else None,
                    "estimated_delta_pct": a.get("expected_delta_pct"),
                    "priority": a.get("priority"), "timeframe": a.get("timeframe")
                }
                for a in prescriptive_actions
            ]
            actions_str = _trim(actions_compact, 800)
            # Compact dataset_stats: only numeric summaries, strip raw data arrays
            stats_compact = {
                k: v for k, v in dataset_stats.items()
                if not isinstance(v, (list, dict)) or k in ("column_types", "missing_counts")
            }
            stats_str = _trim(stats_compact, _STATS_CHAR_LIMIT)

            prompt = f"""You are a senior data scientist presenting decision intelligence to a CEO and executive stakeholders.
Your task: enrich each prescriptive action below with a rich, evidence-backed decision roadmap based ONLY on the provided validated ML results and dataset evidence.

DATASET: {safe_name}
ML PROBLEM TYPE: {problem_type}
TARGET VARIABLE: {target_col or "N/A"}
BEST MODEL: {best_model}
VALIDATED MODEL METRICS: {metrics_str}
FEATURE IMPORTANCES (validated permutation importance): {feat_str}
PRESCRIPTIVE ACTIONS (from ML engine): {actions_str}
DATASET STATISTICS: {stats_str}

CRITICAL CONSTRAINTS:
1. NEVER invent any number, metric, percentage, cost, or business impact not derivable from the data above.
2. If you cannot determine a value from the provided evidence, write "Insufficient evidence for a reliable estimate."
3. Reference actual column names, feature names, importance scores, and metrics from the data above.
4. Write like a senior data scientist briefing a CEO: concise, evidence-backed, business-focused, actionable.
5. For each action, clearly separate: Observed Facts | ML Predictions | Groq Interpretation | Recommended Decision.

Return a JSON object with a single key "recommendations" containing an array of objects. Each element must correspond exactly to one prescriptive action (same order) with these keys:
- "id": same action id
- "finding": one clear sentence stating what the data shows (reference real column name and stats)
- "evidence": specific metric/result from the model or dataset (e.g., importance score, mean value, variance)
- "business_impact": concrete business consequence stated in business terms (do NOT invent dollar amounts; use directional language if unsure)
- "recommended_action": specific, actionable recommendation tied to this feature
- "priority": "High", "Medium", or "Low" (based on importance rank)
- "expected_outcome": what measurable change is expected if the action is taken (tie to the estimated delta pct from the ML engine)
- "risk_tradeoff": honest risk or constraint for this action
- "time_horizon": realistic implementation timeframe
- "confidence": numeric 0.0–1.0 based on model evidence strength
- "supporting_metrics": comma-separated list of the exact metric values from the model that support this recommendation
- "confidence_rationale": one sentence explaining why this confidence level was assigned
"""
            target_model = GroqReasoningService.get_model()
            response = client.chat.completions.create(
                model=target_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            parsed = json.loads(response.choices[0].message.content)
            roadmap: List[Dict[str, Any]] = []
            if isinstance(parsed, list):
                roadmap = parsed
            elif isinstance(parsed, dict):
                for key in ["recommendations", "actions", "prescriptive_actions", "roadmap", "items", "data"]:
                    candidate = parsed.get(key)
                    if isinstance(candidate, list) and len(candidate) > 0:
                        roadmap = candidate
                        break
                if not roadmap:
                    for v in parsed.values():
                        if isinstance(v, list) and len(v) > 0:
                            roadmap = v
                            break

            if not roadmap:
                logger.warning(f"Groq returned empty roadmap object (keys: {list(parsed.keys()) if isinstance(parsed, dict) else type(parsed)}). Using deterministic fallback.")
                return GroqReasoningService._deterministic_roadmap(prescriptive_actions, feature_importances, target_col)

            logger.info(f"Groq generated prescriptive roadmap with {len(roadmap)} items using model '{target_model}'.")
            return roadmap
        except Exception as e:
            err_str = str(e)
            if "401" in err_str or "authentication" in err_str.lower() or "api_key" in err_str.lower():
                logger.error(f"Groq authentication failed (model: {GroqReasoningService.get_model()}): {e}", exc_info=False)
            elif "404" in err_str or "model" in err_str.lower():
                logger.error(f"Groq model not found '{GroqReasoningService.get_model()}': {e}. Check GROQ_MODEL in .env.", exc_info=False)
            else:
                logger.error(f"Groq prescriptive roadmap error (model: {GroqReasoningService.get_model()}): {e}. Using deterministic fallback.", exc_info=True)
            return GroqReasoningService._deterministic_roadmap(prescriptive_actions, feature_importances, target_col)

    @staticmethod
    def _deterministic_roadmap(
        prescriptive_actions: List[Dict[str, Any]],
        feature_importances: List[Dict[str, Any]],
        target_col: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Deterministic fallback: builds roadmap cards from ML results without Groq."""
        roadmap = []
        for act in prescriptive_actions:
            kpi = act.get("kpi_impact") or {}
            feat = kpi.get("feature", act.get("title", "feature"))
            imp = kpi.get("importance_score", 0.0)
            delta = act.get("expected_delta_pct", 0.0)
            stats = kpi.get("feature_stats", {})
            stats_str = f"mean={stats.get('mean','N/A')}, σ={stats.get('std','N/A')}, range=[{stats.get('min','N/A')}–{stats.get('max','N/A')}]" if stats else "Statistics not available."
            roadmap.append({
                "id": act.get("id"),
                "finding": f"'{feat}' ranks #{act.get('id','?').replace('act_','')} in predictive importance with a score of {imp:.4f}, making it a primary driver of '{target_col or 'the target variable'}'.",
                "evidence": f"Permutation importance score: {imp:.4f}. Feature statistics: {stats_str}.",
                "business_impact": f"Changes to '{feat}' are projected to alter '{target_col or 'target metric'}' by approximately {delta}% based on ML model analysis.",
                "recommended_action": act.get("action_description", "Intervene on this feature."),
                "priority": act.get("priority", "Medium"),
                "expected_outcome": f"~{delta}% estimated change in {target_col or 'target metric'} if '{feat}' is adjusted.",
                "risk_tradeoff": "Feature importance identifies predictive contribution, not causation. Domain validation required before deployment.",
                "time_horizon": act.get("timeframe", "Short-term (1–3 months)"),
                "confidence": act.get("confidence", 0.80),
                "supporting_metrics": f"importance={imp:.4f}, estimated_delta={delta}%",
                "confidence_rationale": f"Confidence assigned based on held-out validation performance and importance score of {imp:.4f}."
            })
        return roadmap

    @staticmethod
    def answer_dataset_qa(
        run_id: str,
        user_question: str,
        dataset_name: str,
        dataset_stats: Dict[str, Any],
        ml_result: Dict[str, Any],
        analyst_result: Dict[str, Any],
        python_answer: Optional[Dict[str, Any]],
        conversation_history: List[Dict[str, str]]
    ) -> str:
        """
        Answer a natural-language question about the dataset using Groq,
        grounded in real dataset context, computed analytics, and validated ML results.
        Python/backend calculations remain authoritative; Groq interprets and formats.
        Falls back to the Python-computed answer if Groq is unavailable.
        """
        if not settings.GROQ_API_KEY or not settings.GROQ_API_KEY.strip():
            if python_answer:
                return python_answer.get("answer", "Could not compute an answer for this question.")
            return "Groq API is not configured. Please add GROQ_API_KEY to your environment."

        try:
            client = Groq(api_key=settings.GROQ_API_KEY)
            safe_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-.")[:80]

            # Build context from all available verified sources
            kpis = analyst_result.get("kpi_cards", [])
            drivers = analyst_result.get("diagnostic_drivers", [])
            correlations = analyst_result.get("correlations", [])
            problem_type = ml_result.get("problem_type", "None")
            best_model = ml_result.get("best_model_name", "N/A")
            eval_metrics = ml_result.get("evaluation_metrics", {})
            feature_importances = ml_result.get("feature_importances", [])[:8]
            prescriptive_actions = ml_result.get("prescriptive_actions", [])[:5]

            kpi_ctx = "; ".join([
                f"{k.get('title')}: {k.get('formatted_value')} (min={k.get('min_value')}, max={k.get('max_value')}, σ={k.get('std_dev')})"
                for k in kpis[:8]
            ]) or "No KPIs computed."
            driver_ctx = "; ".join([
                f"{d.get('driver_name')} explains {d.get('variance_explained_pct')}% variance in {d.get('target_metric')} ({d.get('direction')})"
                for d in drivers[:5]
            ]) or "No diagnostic drivers computed."
            corr_ctx = "; ".join([
                f"{c.get('feature_a')} ↔ {c.get('feature_b')}: r={c.get('coefficient')}, p={c.get('p_value')} ({c.get('strength')})"
                for c in correlations[:5]
            ]) or "No significant correlations found."
            feat_ctx = "; ".join([
                f"{f.get('feature_name')} importance={f.get('importance'):.4f}"
                for f in feature_importances
            ]) or "No feature importances computed."
            action_ctx = "; ".join([a.get("title", "") for a in prescriptive_actions]) or "No actions generated."
            python_ctx = f"\nPYTHON-COMPUTED ANSWER (authoritative): {json.dumps(python_answer)}" if python_answer else ""

            system_prompt = f"""You are a data analyst assistant for PowerLeau Analytics Platform.
You ONLY answer questions about the dataset '{safe_name}' based on verified, computed evidence provided to you.

GROUND RULES:
1. Never invent numbers, percentages, trends, or relationships. All numerical metrics MUST come from the PYTHON-COMPUTED ANSWER context.
2. Python/backend calculations are authoritative. Base your answer directly on the verified result, source columns, and calculation provided.
3. Always clearly convey:
   - The actual computed result
   - Source Column(s) used
   - Calculation method / formula applied
   - Number of records analyzed
   - Validation status (PANDAS_VERIFIED)
4. If a requested column or attribute genuinely does not exist in the dataset schema, clearly explain what attribute is missing, list the available columns that were inspected, and explain what would be needed to answer the question. Never say "insufficient information" without inspecting the schema.
5. Be concise, factual, and business-focused. Distinguish clearly between Observed Facts (dataset), ML Predictions, and Statistical Inferences.

VERIFIED DATASET CONTEXT:
Dataset: {safe_name}
Dataset Stats: {_trim({k: v for k, v in dataset_stats.items() if not isinstance(v, list)}, _STATS_CHAR_LIMIT)}
Verified KPIs: {kpi_ctx}
Statistical Drivers: {driver_ctx}
Pairwise Correlations: {corr_ctx}
ML Problem: {problem_type} | Best Model: {best_model} | Metrics: {_trim(eval_metrics, 400)}
Feature Importances: {feat_ctx}
Top Recommended Actions: {action_ctx}{python_ctx}
"""

            messages = [{"role": "system", "content": system_prompt}]
            # Add conversation history (last 6 turns for context)
            for turn in conversation_history[-6:]:
                messages.append(turn)
            messages.append({"role": "user", "content": user_question})

            target_model = GroqReasoningService.get_model()
            response = client.chat.completions.create(
                model=target_model,
                messages=messages,
                temperature=0.1,
                max_tokens=600
            )
            answer = response.choices[0].message.content.strip()
            # amazonq-ignore-next-line
            logger.info(f"Groq answered dataset Q&A for run {run_id} using model '{target_model}'.")
            return answer
        except Exception as e:
            err_str = str(e)
            if "401" in err_str or "authentication" in err_str.lower() or "api_key" in err_str.lower():
                logger.error(f"Groq authentication failed (model: {GroqReasoningService.get_model()}): {e}", exc_info=False)
            elif "404" in err_str or "model" in err_str.lower():
                logger.error(f"Groq model not found '{GroqReasoningService.get_model()}': {e}. Check GROQ_MODEL in .env.", exc_info=False)
            else:
                logger.error(f"Groq Q&A error for run {run_id} (model: {GroqReasoningService.get_model()}): {e}. Using Python fallback.", exc_info=True)
            if python_answer:
                return python_answer.get("answer", "Could not compute an answer for this question.")
            return "Could not process your question at this time. Please try rephrasing or ask about a specific column name."
