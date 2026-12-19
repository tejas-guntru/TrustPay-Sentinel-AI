"""Narrow write contracts. Extend the allowlists before accepting new input formats."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Money = Annotated[int, Field(strict=True, ge=0, le=2**63 - 1)]
money = TypeAdapter(Money)


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class NormalizedData(Metadata):
    amount_minor_units: Money | None = None
    currency: Literal["INR"] | None = None
    intent: Literal["refund", "send", "receive", "request", "unknown"] | None = None
    channel: (
        Literal[
            "manual", "sms", "messaging_app", "phone_call", "qr", "payment_app", "email"
        ]
        | None
    ) = None


class AuditMetadata(Metadata):
    outcome: Literal["success", "failure", "denied"] | None = None
    synthetic: bool | None = None


def check_sanitized(value):
    if isinstance(value, dict):
        for key, item in value.items():
            check_sanitized(key)
            check_sanitized(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            check_sanitized(item)
    elif isinstance(value, str) and re.search(
        r"(?i)(?:^|[^a-z])otp(?:$|[^a-z])|password|passcode|\bpin\b|upi[ _-]?pin|api[ _-]?key|secret|token|authorization|account[ _-]?(number|no)|raw[ _-]?(body|audio|request)|(?:\d[ -]?){12,}|://[^/ ]+@",
        value,
    ):
        raise ValueError("Unsanitized data")


def validate_record(row):
    table = row.__tablename__
    if table == "input_records":
        NormalizedData.model_validate(row.normalized_data)
    elif table == "scam_events":
        NormalizedData.model_validate(row.event_data)
    elif table == "audit_logs":
        AuditMetadata.model_validate(row.sanitized_metadata)
    elif table == "recipient_interactions" and row.amount_minor_units is not None:
        money.validate_python(row.amount_minor_units)
    elif table == "evidence_records":
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,255}", row.storage_reference):
            raise ValueError("Use an opaque evidence key")
    elif table == "graph_edges" and row.relationship_type in {
        "same_recipient",
        "same_payment_purpose",
        "shared_indicator",
        "identity_contradiction",
    }:
        if row.source_event_id > row.target_event_id:
            row.source_event_id, row.target_event_id = (
                row.target_event_id,
                row.source_event_id,
            )

    for field in (
        "sanitized_content",
        "input_source",
        "session_type",
        "model_name",
        "model_version",
        "error_code",
        "entity_type",
        "report_type",
        "validation_errors",
        "feature_value",
        "event_data",
        "sanitized_reason",
        "sanitized_summary",
        "explanation",
        "reason_codes",
        "warning_message",
        "verification_questions",
        "original_filename_sanitized",
        "external_reference",
        "masked_identifier",
        "display_name",
        "action",
    ):
        check_sanitized(getattr(row, field, None))
