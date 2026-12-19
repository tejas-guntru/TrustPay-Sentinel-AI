from pydantic import Field, model_validator

from .common import Contract, Ref, Version, Instant
from .inputs import NormalizedInput
from .features import ExtractedFeatureSet
from .evidence import EvidenceReference
from .enums import Language


class ModelContext(Contract):
    captured_at: Instant | None = None
    client_version: Version | None = None
    policy_version: Version | None = None
    consent_reference: Ref | None = None


class ModelInput(Contract):
    analysis_reference: Ref
    input_reference: Ref
    normalized_input: NormalizedInput
    extracted_features: ExtractedFeatureSet
    available_evidence: list[EvidenceReference] = Field(max_length=32)
    requested_language: Language
    model_context: ModelContext

    def check_evidence(self, references: list[str]) -> None:
        """Check IDs against the caller-authorized evidence for this analysis."""
        if not set(references).issubset({item.evidence_id for item in self.available_evidence}):
            raise ValueError("Evidence outside analysis")

    @model_validator(mode="after")
    def check_scope(self):
        if not self.input_reference == self.normalized_input.input_reference == self.extracted_features.input_reference:
            raise ValueError("Input mismatch")
        if len({e.evidence_id for e in self.available_evidence}) != len(self.available_evidence):
            raise ValueError("Duplicate evidence")
        return self
