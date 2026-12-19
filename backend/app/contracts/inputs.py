from typing import Annotated, Literal

from pydantic import Field, model_validator, StrictStr, AfterValidator

from .common import Contract, Text, Ref, Money, Confidence, Instant, Version, ValidationState, Refs, clean, reviewed, Reviewed
from .enums import InputType, Channel, Language

def address(value):
    if ".." in value or ".@" in value or value.endswith((".", "-")):
        raise ValueError("Malformed payment address")
    return clean(value)


Upi = Annotated[StrictStr, Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$"), AfterValidator(address)]
Masked = Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^\*{2,12}[A-Za-z0-9]{0,3}$"), AfterValidator(clean)]


class Context(Contract):
    source: Channel
    expected_amount_minor_units: Money | None = None
    expected_recipient: Text | None = None
    payment_purpose: Literal["personal","shopping","merchant","refund","bill","loan","recruitment","investment","donation","other","unknown"] | None = None
    purpose_description: Reviewed | None = None
    requested_action: Literal["send","receive","approve_collect","scan_qr","open_link","unknown"] | None = None
    familiarity: Literal["known","previously_paid","first_time","unknown"] | None = None
    details: Reviewed | None = None
    claimed_sender: Text | None = None
    origin: Literal["user_declared","user_corrected","ocr","document","speech","qr","uri"] | None = None
    corrected_from: Literal["ocr","document","speech","qr","uri"] | None = None


class ManualPayment(Contract):
    upi_id: Upi
    amount_minor_units: Money
    currency: Literal["INR"]
    claimed_recipient_name: Text | None = None
    transaction_reference: Text | None = None
    note: Reviewed | None = None
    intent: Literal["receive", "pay", "unknown", "send", "verify", "unsure"]


class UpiId(Contract):
    identifier: Upi
    declared_recipient_name: Text | None = None


class UpiLink(Contract):
    link_text: Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^(?i:upi)://.+"), AfterValidator(reviewed)]
    source_channel: Channel


class QRCode(Contract):
    decoded_content: Reviewed
    format_metadata: Version | None = None
    evidence_reference: Ref | None = None


class Message(Contract):
    sanitized_text: Reviewed
    masked_sender_reference: Masked | None = None
    source_channel: Channel
    language: Language


class SMS(Message):
    source_channel: Literal["sms"]


class ScamMessage(Message):
    pass


class Screenshot(Contract):
    sanitized_extracted_text: Reviewed
    evidence_reference: Ref
    extraction_metadata: Version | None = None


class InvoiceFields(Contract):
    description: Reviewed
    invoice_reference: Ref | None = None


class Invoice(Contract):
    extracted_fields: InvoiceFields
    merchant_reference: Ref | None = None
    amount_minor_units: Money | None = None
    currency: Literal["INR"] | None = None
    evidence_reference: Ref


class PaymentReceipt(Contract):
    evidence_reference: Ref
    verification_provenance: Literal["user_reported", "unverified"]
    sanitized_extracted_text: Reviewed | None = None
    masked_transaction_reference: Masked | None = None
    claimed_amount_minor_units: Money | None = None
    currency: Literal["INR"] | None = None
    claimed_payment_status: Literal["pending", "successful", "failed", "unknown"] | None = None

    @model_validator(mode="after")
    def content(self):
        if not self.sanitized_extracted_text and not (self.masked_transaction_reference and self.claimed_amount_minor_units and self.currency and self.claimed_payment_status):
            raise ValueError("Missing receipt content")
        return self


class VoiceTranscript(Contract):
    sanitized_transcript: Reviewed
    language: Language
    consent_reference: Ref
    transcription_confidence: Confidence | None = None


class URL(Contract):
    url_text: Annotated[StrictStr, Field(min_length=1, max_length=500, pattern=r"^(?i:https?)://[^\s]+$"), AfterValidator(reviewed)]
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
        if self.context.corrected_from and self.context.origin != "user_corrected":
            raise ValueError("Invalid correction source")
        if self.input_type == "voice_transcript" and self.payload.transcription_confidence is not None and self.context.origin in ("user_declared","user_corrected"):
            raise ValueError("Confidence belongs to machine transcript")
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
