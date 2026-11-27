import pytest
from pydantic import ValidationError
from backend.utils.config import Settings
from backend.ai.groq_service import GroqReasoningService
from backend.processing.engine import AdaptiveComputeEngine
import pandas as pd

def test_jwt_secret_validation():
    # Valid secret (>= 32 chars)
    s = Settings(JWT_SECRET="a" * 32)
    assert len(s.JWT_SECRET) == 32

    # Invalid secret (< 32 chars)
    with pytest.raises(ValidationError):
        Settings(JWT_SECRET="short_secret")

def test_twilio_alias_handling():
    # Provide TWILIO_WHATSAPP_NUMBER
    s = Settings(
        JWT_SECRET="a" * 32,
        TWILIO_WHATSAPP_NUMBER="whatsapp:+1234567890"
    )
    assert s.TWILIO_WHATSAPP_FROM == "whatsapp:+1234567890"

def test_groq_get_model_fallback(monkeypatch):
    import backend.ai.groq_service as groq_mod
    
    # Non-empty configured model
    monkeypatch.setattr(groq_mod.settings, "GROQ_MODEL", "custom/model-v1")
    assert GroqReasoningService.get_model() == "custom/model-v1"

    # Empty configured model falls back to openai/gpt-oss-120b
    monkeypatch.setattr(groq_mod.settings, "GROQ_MODEL", "   ")
    assert GroqReasoningService.get_model() == "openai/gpt-oss-120b"

def test_adaptive_compute_engine_pandas():
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    stats = AdaptiveComputeEngine.get_summary_stats(df)
    assert stats["engine_used"] == "pandas"
    assert stats["row_count"] == 3
    assert stats["col_count"] == 2
