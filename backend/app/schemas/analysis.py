import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class Context(Fields):
    source: Literal["manual", "sms", "messaging_app", "phone_call", "email", "qr", "payment_app", "other"]


class AnalysisRequest(Fields):
    schema_version: Literal["0.1"]
    client_request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    input_type: Literal["manual_payment"]
    upi_id: str = Field(max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$")
    amount_minor_units: int = Field(ge=1, le=100_000_000)
    currency: Literal["INR"]
    note: str = Field(min_length=1, max_length=500)
    intent: Literal["receive", "pay", "unknown", "send"]
    context: Context
    language: Literal["en", "te", "hi"]
    client_version: str = Field(pattern=r"^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$")

    @model_validator(mode="before")
    @classmethod
    def legacy_rupees(cls, data):
        if isinstance(data, dict) and "amount" in data:
            data = data.copy()
            value = data.pop("amount")
            if "amount_minor_units" in data or not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", str(value)):
                raise ValueError("Invalid amount")
            data["amount_minor_units"] = int(Decimal(str(value)) * 100)
        return data

    @field_validator("upi_id", "note", "client_request_id")
    @classmethod
    def sanitized(cls, value, info):
        if info.field_name == "note":
            from app.contracts.common import reviewed
            return reviewed(value)
        return sanitized_text(value, info.field_name)


def sanitized_text(value: str, field: str) -> str:
    if not value.strip() or re.search(
        r"(?i)(?:otp|pin|cvv)\s*[:=-]?\s*\d{3,8}|(?:account|card)[ _-]?(?:no|number)\b|\b(?:otp|pin|password|passcode|secret|token|bearer|cvv|authorization)\b|upi[ _-]?pin|api[ _-]?key|(?:\d[ -]?){12,}|\b\d{4,8}\b|[\x00-\x08\x0b-\x1f]", value
    ):
        # UUIDs are identifiers, not unlabelled numeric codes.
        if field != "client_request_id" or not re.fullmatch(r"(?i)[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", value):
            raise ValueError("Remove sensitive data")
    return value


class Unavailable(BaseModel):
    schema_version: Literal["0.1"] = "0.1"
    request_id: str
    status: Literal["analysis_unavailable"] = "analysis_unavailable"
    analysis_source: Literal["backend"] = "backend"
    risk_score: None = None
    confidence: None = None
    risk_level: Literal["unknown"] = "unknown"
    reasons: list[str] = Field(default_factory=list)
    recommended_action: Literal["insufficient_information"] = "insufficient_information"
    message: str = "Request validated. Backend fraud detection is not yet available."
