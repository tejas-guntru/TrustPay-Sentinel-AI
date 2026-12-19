from typing import Annotated, Literal

from pydantic import Field, model_validator, StrictStr, AfterValidator

from .common import Contract, Text, Ref, Money, Confidence, Instant, Version, ValidationState, Refs, clean
from .enums import InputType, Channel, Language

Upi = Annotated[StrictStr, Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$"), AfterValidator(clean)]
Masked = Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^\*{2,12}[A-Za-z0-9]{0,3}$"), AfterValidator(clean)]


class Context(Contract):
    source: Channel


class ManualPayment(Contract):
    upi_id: Upi
    amount_minor_units: Money
    currency: Literal["INR"]
    note: Text
    intent: Literal["receive", "pay", "unknown", "send"]


class UpiId(Contract):
    identifier: Upi
    declared_recipient_name: Text | None = None


class UpiLink(Contract):
    link_text: Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^upi://pay\?.+"), AfterValidator(clean)]
    source_channel: Channel


class QRCode(Contract):
    decoded_content: Text
    format_metadata: Version | None = None
    evidence_reference: Ref | None = None


class Message(Contract):
    sanitized_text: Text
    masked_sender_reference: Masked | None = None
    source_channel: Channel
    language: Language


class SMS(Message):
    source_channel: Literal["sms"]


class ScamMessage(Message):
    pass


class Screenshot(Contract):
    sanitized_extracted_text: Text
    evidence_reference: Ref
    extraction_metadata: Version | None = None


class InvoiceFields(Contract):
    description: Text
    invoice_reference: Ref | None = None


class Invoice(Contract):
    extracted_fields: InvoiceFields
    merchant_reference: Ref | None = None
    amount_minor_units: Money
    currency: Literal["INR"]
    evidence_reference: Ref


class PaymentReceipt(Contract):
    masked_transaction_reference: Masked
    claimed_amount_minor_units: Money
    currency: Literal["INR"]
    claimed_payment_status: Literal["pending", "successful", "failed", "unknown"]
    evidence_reference: Ref
    verification_provenance: Literal["user_reported", "unverified"]


class VoiceTranscript(Contract):
    sanitized_transcript: Text
    language: Language
    consent_reference: Ref
    transcription_confidence: Confidence | None = None


class URL(Contract):
    url_text: Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^https?://[A-Za-z0-9.-]+(?:[/?#].*)?$"), AfterValidator(clean)]
    source_channel: Channel


PAYLOADS = {
    InputType.MANUAL_PAYMENT: ManualPayment,
    InputType.UPI_ID: UpiId,
    InputType.UPI_LINK: UpiLink,
    InputType.QR_CODE: QRCode,
    InputType.SMS: SMS,
    InputType.SCAM_MESSAGE: ScamMessage,
    InputType.SCREENSHOT: Screenshot,
    InputType.INVOICE: Invoice,
    InputType.PAYMENT_RECEIPT: PaymentReceipt,
    InputType.VOICE_TRANSCRIPT: VoiceTranscript,
    InputType.URL: URL,
}


class Fields(Contract):
    """A bounded union of allowed payloads, selected by the envelope discriminator."""
    input_type: InputType

    @classmethod
    def select(cls, data, key):
        if isinstance(data, dict) and data.get(key) is not None:
            kind = InputType(data.get("input_type"))
            data = {**data, key: PAYLOADS[kind].model_validate(data[key])}
        return data


Payload = ManualPayment | UpiId | UpiLink | QRCode | SMS | ScamMessage | Screenshot | Invoice | PaymentReceipt | VoiceTranscript | URL


class InputEnvelope(Fields):
    schema_version: Literal["1.0"]
    client_request_id: Ref
    input_source: Channel
    language: Language
    client_version: Annotated[str, Field(pattern=r"^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$")]
    captured_at: Instant | None = None
    payload: Payload
    context: Context

    @model_validator(mode="before")
    @classmethod
    def select_payload(cls, data):
        return cls.select(data, "payload")

    @model_validator(mode="after")
    def provenance(self):
        if self.input_source != self.context.source or getattr(self.payload, "source_channel", self.input_source) != self.input_source:
            raise ValueError("Conflicting sources")
        if getattr(self.payload, "language", self.language) != self.language:
            raise ValueError("Conflicting languages")
        return self


class NormalizedInput(Fields):
    normalization_version: Version
    input_reference: Ref
    normalized_fields: Payload | None
    validation_status: ValidationState
    validation_errors: Refs
    source_metadata: Context
    normalized_at: Instant

    @model_validator(mode="before")
    @classmethod
    def select_payload(cls, data):
        return cls.select(data, "normalized_fields")

    @model_validator(mode="after")
    def state(self):
        if getattr(self.normalized_fields, "source_channel", self.source_metadata.source) != self.source_metadata.source:
            raise ValueError("Conflicting sources")
        if (self.validation_status in ("valid", "partial")) != (self.normalized_fields is not None):
            raise ValueError("Inconsistent fields")
        if (self.validation_status in ("invalid", "partial")) != bool(self.validation_errors):
            raise ValueError("Inconsistent errors")
        return self
