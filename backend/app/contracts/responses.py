from typing import Literal
from pydantic import Field, model_validator

from .common import Contract, Duration, Ref, Text
from .enums import AnalysisSource, AnalysisStatus, ReasonCode
from .model_output import ModelOutput
from .assessment import RiskAssessment
from .interventions import InterventionRecommendation


class AnalysisResponse(Contract):
    schema_version: Literal["1.0"]
    request_id: Ref
    client_request_id: Ref
    status: AnalysisStatus
    analysis_source: AnalysisSource
    assessment: RiskAssessment | None
    model_outputs: list[ModelOutput] = Field(max_length=32)
    interventions: list[InterventionRecommendation] = Field(max_length=8)
    warnings: list[ReasonCode] = Field(max_length=15)
    message: Text
    processing_time_ms: Duration

    @model_validator(mode="after")
    def consistent(self):
        if self.status in ("completed","partial"):
            if (not self.assessment or self.status != self.assessment.status
                    or self.model_outputs != self.assessment.model_outputs):
                raise ValueError("Assessment mismatch")
        elif self.assessment or self.model_outputs or self.interventions:
            raise ValueError("No completed data expected")
        if self.status == "analysis_unavailable" and "MODEL_UNAVAILABLE" not in self.warnings:
            raise ValueError("Missing unavailability warning")
        return self
