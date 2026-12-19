from pydantic import Field, model_validator

from .common import Contract, Confidence, Duration, Ref, Refs, Score, Text, Version
from .enums import ExecutionStatus, ReasonCode, RiskLevel, Sufficiency


class ModelOutput(Contract):
    model_id: Ref
    model_name: Text
    model_version: Version
    execution_status: ExecutionStatus
    risk_score: Score | None
    confidence: Confidence | None
    risk_level: RiskLevel
    evidence_sufficiency: Sufficiency
    reason_codes: list[ReasonCode] = Field(max_length=15)
    evidence_references: Refs
    execution_time_ms: Duration
    error_code: Ref | None
    warnings: list[Text] = Field(max_length=16)

    @model_validator(mode="after")
    def consistent(self):
        if self.execution_status == "completed":
            if (self.risk_score is None or self.confidence is None or self.risk_level == "unknown"
                    or self.evidence_sufficiency not in ("sufficient","limited") or self.error_code is not None):
                raise ValueError("Incomplete or contradictory model result")
        elif self.risk_score is not None or self.confidence is not None or self.risk_level != "unknown":
            raise ValueError("Unavailable output must be unscored")
        if self.execution_status == "insufficient_evidence" and self.evidence_sufficiency != "insufficient":
            raise ValueError("Insufficient evidence must be explicit")
        if (self.execution_status == "failed") != (self.error_code is not None):
            raise ValueError("Only failures require error codes")
        return self
