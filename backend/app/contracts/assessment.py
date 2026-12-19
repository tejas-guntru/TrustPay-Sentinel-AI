from typing import Literal
from pydantic import Field, StrictInt, model_validator

from .common import Contract, Confidence, Instant, Ref, Refs, Score, Text, Version
from .enums import Action, RiskLevel, ReasonCode, Sufficiency
from .model_output import ModelOutput


class RiskAssessment(Contract):
    assessment_reference: Ref
    assessment_version: StrictInt = Field(ge=1, le=2147483647)
    status: Literal["completed","partial","analysis_unavailable"]
    final_risk_score: Score | None
    confidence: Confidence | None
    risk_level: RiskLevel
    evidence_sufficiency: Sufficiency
    model_outputs: list[ModelOutput] = Field(max_length=32)
    missing_models: Refs
    reason_codes: list[ReasonCode] = Field(max_length=15)
    explanation: Text
    recommended_action: Action
    fusion_engine_version: Version
    created_at: Instant

    @model_validator(mode="after")
    def consistent(self):
        ids = {m.model_id for m in self.model_outputs}
        if len(ids) != len(self.model_outputs) or ids.intersection(self.missing_models):
            raise ValueError("Ambiguous model identity")
        completed = sum(m.execution_status == "completed" for m in self.model_outputs)
        incomplete = bool(self.missing_models) or completed != len(ids)
        if self.status == "analysis_unavailable":
            if (completed or self.final_risk_score is not None or self.confidence is not None
                    or self.risk_level != "unknown" or self.recommended_action != "insufficient_information"
                    or self.evidence_sufficiency not in ("unknown","insufficient")):
                raise ValueError("Unavailable assessment must be unscored")
        elif (not completed or incomplete != (self.status == "partial")
              or self.final_risk_score is None or self.confidence is None or self.risk_level == "unknown"
              or self.evidence_sufficiency not in ("limited","sufficient")):
            raise ValueError("Contradictory assessment")
        return self
