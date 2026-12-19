from enum import StrEnum

class InputType(StrEnum):
    MANUAL_PAYMENT = "manual_payment"
    UPI_ID = "upi_id"
    UPI_LINK = "upi_link"
    QR_CODE = "qr_code"
    SMS = "sms"
    SCAM_MESSAGE = "scam_message"
    SCREENSHOT = "screenshot"
    INVOICE = "invoice"
    PAYMENT_RECEIPT = "payment_receipt"
    VOICE_TRANSCRIPT = "voice_transcript"
    URL = "url"


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"
    ANALYSIS_UNAVAILABLE = "analysis_unavailable"


class ExecutionStatus(StrEnum):
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class Sufficiency(StrEnum):
    SUFFICIENT = "sufficient"
    LIMITED = "limited"
    INSUFFICIENT = "insufficient"
    UNKNOWN = "unknown"


class AnalysisSource(StrEnum):
    BACKEND = "backend"
    ON_DEVICE_RULES = "on_device_rules"


class Language(StrEnum):
    EN = "en"
    TE = "te"
    HI = "hi"


class Action(StrEnum):
    PROCEED_WITH_CAUTION = "proceed_with_caution"
    VERIFY_RECIPIENT = "verify_recipient"
    VERIFY_PAYMENT_PURPOSE = "verify_payment_purpose"
    CONTACT_TRUSTED_PERSON = "contact_trusted_person"
    RECOMMEND_CANCELLATION = "recommend_cancellation"
    REPORT_SUSPICIOUS_ACTIVITY = "report_suspicious_activity"
    INSUFFICIENT_INFORMATION = "insufficient_information"


class Channel(StrEnum):
    DIRECT = "direct"
    WEBSITE = "website"
    IN_PERSON = "in_person"
    UNKNOWN = "unknown"
    MANUAL = "manual"
    SMS = "sms"
    MESSAGING_APP = "messaging_app"
    PHONE_CALL = "phone_call"
    EMAIL = "email"
    QR = "qr"
    PAYMENT_APP = "payment_app"
    OTHER = "other"


class InterventionType(StrEnum):
    CONTEXTUAL_WARNING = "contextual_warning"
    RECIPIENT_VERIFICATION = "recipient_verification"
    PURPOSE_VERIFICATION = "purpose_verification"
    TRUSTED_CONTACT_ASSISTANCE = "trusted_contact_assistance"
    COOLING_OFF_RECOMMENDATION = "cooling_off_recommendation"
    DEAD_MANS_SWITCH = "dead_mans_switch"
    TRUSTPAY_DEAL = "trustpay_deal"


class ReasonCode(StrEnum):
    PAYMENT_INTENT_CONTRADICTION = "PAYMENT_INTENT_CONTRADICTION"
    SUSPICIOUS_URGENCY = "SUSPICIOUS_URGENCY"
    SECRECY_REQUEST = "SECRECY_REQUEST"
    CREDENTIAL_REQUEST = "CREDENTIAL_REQUEST"
    UNKNOWN_RECIPIENT = "UNKNOWN_RECIPIENT"
    UNUSUAL_AMOUNT = "UNUSUAL_AMOUNT"
    RECIPIENT_IDENTITY_MISMATCH = "RECIPIENT_IDENTITY_MISMATCH"
    SUSPICIOUS_QR_CONTENT = "SUSPICIOUS_QR_CONTENT"
    SUSPICIOUS_URL = "SUSPICIOUS_URL"
    PAYMENT_CONFIRMATION_UNVERIFIED = "PAYMENT_CONFIRMATION_UNVERIFIED"
    REPEATED_PAYMENT_REQUEST = "REPEATED_PAYMENT_REQUEST"
    AMOUNT_ESCALATION = "AMOUNT_ESCALATION"
    PAYMENT_PURPOSE_MISMATCH = "PAYMENT_PURPOSE_MISMATCH"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"

    @property
    def localization_key(self) -> str:
        return "reason." + self.value.lower()
