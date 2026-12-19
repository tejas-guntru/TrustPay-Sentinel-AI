from typing import Literal
from pydantic import model_validator

from .common import Contract, Ref, Confidence, Text


class EvidenceReference(Contract):
    evidence_id: Ref
    evidence_type: Literal["screenshot", "qr_image", "invoice", "payment_receipt",
                           "message", "transcript", "transaction_reference", "indicator"]
    source_type: Literal["user_provided", "locally_extracted", "model_generated",
                         "authorized_external", "synthetic_fixture"]
    source_reference: Ref
    sanitized_description: Text
    field_reference: Ref | None = None
    confidence: Confidence | None = None
    verification_status: Literal["unverified", "externally_verified", "failed"]

    @model_validator(mode="after")
    def provenance(self):
        if self.verification_status == "externally_verified" and self.source_type != "authorized_external":
            raise ValueError("Missing provider provenance")
        return self
