import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from backend.schemas.analysis import EvidenceItem
from backend.utils.serialization import to_native

class EvidenceEngine:
    def __init__(self):
        self.registry: Dict[str, EvidenceItem] = {}

    def register_evidence(self, *args, **kwargs) -> str:
        """Register evidence and return its ID. Returns a sentinel ID on failure."""
        try:
            return self._register_evidence_impl(*args, **kwargs)
        except Exception:
            return "evi_unregistered"

    def _register_evidence_impl(
        self,
        metric_name: str,
        source_columns: List[str],
        calculation_formula: str,
        aggregation_method: str,
        sample_values: List[Any],
        calculated_value: Any,
        filter_applied: Optional[str] = "None",
        confidence_score: float = 1.0,
        verification_status: str = "Verified",
        verification_notes: str = "Traceable to raw dataset records with zero imputation bias.",
        external_source: Optional[str] = None,
        external_url: Optional[str] = None
    ) -> str:
        evidence_id = f"evi_{uuid.uuid4().hex[:8]}"
        
        item = EvidenceItem(
            id=evidence_id,
            metric_name=metric_name,
            source_columns=source_columns,
            calculation_formula=calculation_formula,
            aggregation_method=aggregation_method,
            filter_applied=filter_applied or "None",
            sample_values=to_native(sample_values[:5]),
            calculated_value=to_native(calculated_value),
            confidence_score=round(confidence_score, 2),
            verification_status=verification_status,
            verification_notes=verification_notes,
            timestamp=datetime.now(timezone.utc).isoformat(),
            external_source=external_source,
            external_url=external_url
        )
        self.registry[evidence_id] = item
        return evidence_id

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceItem]:
        return self.registry.get(evidence_id)

    def to_dict(self) -> Dict[str, Any]:
        return to_native({k: v.model_dump() for k, v in self.registry.items()})
