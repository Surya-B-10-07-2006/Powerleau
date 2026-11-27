import re
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, field_validator
from typing import Dict, Any, Optional
from backend.utils.config import settings
from backend.utils.logger import logger
from backend.database.repositories import AnalysisRunRepository
from backend.security.jwt import get_current_user
from backend.ai.groq_service import GroqReasoningService

try:
    from twilio.rest import Client as TwilioClient
    _TWILIO_AVAILABLE = True
except ImportError:
    TwilioClient = None  # type: ignore
    _TWILIO_AVAILABLE = False

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])

_E164_RE = re.compile(r'^\+[1-9]\d{6,14}$')


class WhatsAppAlertRequest(BaseModel):
    run_id: str
    recipient_phone: str

    @field_validator('recipient_phone')
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = v.strip().removeprefix('whatsapp:')
        if not _E164_RE.match(cleaned):
            raise ValueError('recipient_phone must be in E.164 format, e.g. +14155238886')
        return cleaned


@router.post("/whatsapp")
async def send_whatsapp_alert(
    payload: WhatsAppAlertRequest,
    user_payload: Dict[str, Any] = Depends(get_current_user)
):
    if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
        raise HTTPException(status_code=503, detail="Notification service not configured.")
    if not _TWILIO_AVAILABLE:
        raise HTTPException(status_code=503, detail="Twilio package not installed on this server.")

    run = await AnalysisRunRepository.get_by_id(payload.run_id)
    if not run or not run.get("result"):
        raise HTTPException(status_code=404, detail="Analysis result not found.")
    if run.get("user_id") != user_payload["sub"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    res = run["result"]
    dataset_name = res.get("dataset_name", "Dataset")
    quality_score = res.get("data_quality_score", 100)
    quality_grade = res.get("data_quality_grade", "A")
    narrative = res.get("narrative", {})

    # ── Extract real agent findings ───────────────────────────────────────────
    analyst = res.get("data_analyst", {})
    ds = res.get("data_science", {})

    descriptive_findings = analyst.get("descriptive_findings", [])
    diagnostic_findings = analyst.get("diagnostic_findings", [])
    predictive_findings = ds.get("predictive_findings", [])
    prescriptive_findings = ds.get("prescriptive_findings", [])

    # Fallback: build from raw data if new fields not present (backward compat)
    if not descriptive_findings:
        kpis = analyst.get("kpi_cards", [])
        for k in kpis[:3]:
            descriptive_findings.append(f"{k.get('title')}: {k.get('formatted_value')}")

    if not diagnostic_findings:
        drivers = analyst.get("diagnostic_drivers", [])
        for d in drivers[:3]:
            diagnostic_findings.append(
                f"'{d.get('driver_name')}' explains {d.get('variance_explained_pct')}% variance in '{d.get('target_metric')}'"
            )

    if not predictive_findings:
        best_model = ds.get("best_model_name", "N/A")
        eval_metrics = ds.get("evaluation_metrics", {})
        if eval_metrics:
            metric_str = ", ".join([f"{k}={v}" for k, v in list(eval_metrics.items())[:3]])
            predictive_findings.append(f"{best_model}: {metric_str}")
        fi = ds.get("feature_importances", [])
        if fi:
            top3 = ", ".join([f.get("feature_name", "") for f in fi[:3]])
            predictive_findings.append(f"Top features: {top3}")

    if not prescriptive_findings:
        actions = ds.get("prescriptive_actions", [])
        for a in actions[:3]:
            prescriptive_findings.append(f"{a.get('title')}: {a.get('expected_impact')}")

    # ── Top Insights ──────────────────────────────────────────────────────────
    top_insights = narrative.get("top_insights", [])
    if not top_insights:
        top_insights = (descriptive_findings[:2] + diagnostic_findings[:2] + predictive_findings[:1])[:5]

    # ── Top Recommendation ────────────────────────────────────────────────────
    actions = ds.get("prescriptive_actions", [])
    if actions:
        top_act = actions[0]
        top_recommendation = f"{top_act.get('title')}: {top_act.get('expected_impact')} (confidence={int(top_act.get('confidence', 0) * 100)}%)"
    else:
        top_recommendation = narrative.get("strategic_recommendations", "Review Intelligence Dashboard for recommendations.")

    # ── Generate structured message ───────────────────────────────────────────
    dashboard_link = f"{settings.FRONTEND_URL}/intelligence/{payload.run_id}"

    message_body = GroqReasoningService.generate_whatsapp_summary(
        dataset_name=dataset_name,
        run_id=payload.run_id,
        quality_score=quality_score,
        quality_grade=quality_grade,
        descriptive_findings=descriptive_findings,
        diagnostic_findings=diagnostic_findings,
        predictive_findings=predictive_findings,
        prescriptive_findings=prescriptive_findings,
        top_insights=top_insights,
        top_recommendation=top_recommendation,
        narrative=narrative
    ).replace("{DASHBOARD_LINK}", dashboard_link)

    recipient = f"whatsapp:{payload.recipient_phone}"

    try:
        client = TwilioClient(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        # amazonq-ignore-next-line
        msg = client.messages.create(
            body=message_body,
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=recipient
        )
        logger.info(f"WhatsApp alert sent: SID {msg.sid}")
        return {"success": True, "message_sid": msg.sid, "status": msg.status}
    except Exception as e:
        logger.error(f"Twilio WhatsApp error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to dispatch WhatsApp alert: {str(e)}")
