"""Feature definitions and model projections. Missing evidence never implies safety."""
from app.contracts.enums import InputType
from .extract import PHRASES

ALL = tuple(t.value for t in InputType)
DOC = ("invoice","payment_receipt","screenshot")
QR = ("qr_code","upi_link")
TEXT = (*DOC,"manual_payment","voice_transcript","sms","scam_message","qr_code","upi_link")
MODELS = {}
REGISTRY = {}


def model(n, required, optional, inputs=ALL, dependency=""):
    MODELS[f"3.{n}"] = dict(required=required.split(), optional=optional.split(),
        inputs=inputs, dependency=dependency, missing="insufficient_evidence")


model(1,"intent requested_action","payment_purpose send_count receive_count collect_count refund_count normalized_text language source")
model(2,"intent requested_action","expected_recipient instruction_recipient instruction_amount recipient_identifier expected_amount_minor_units amount_minor_units payment_purpose instructions organization claimed_recipient_name details")
model(3,"recipient_identifier history","familiarity prior_count successful_count first_seen last_seen",ALL,"authorized history")
model(4,"amount_minor_units currency amount_history","sample_count user_history_available recipient_history_available purpose_description payment_purpose sequence_amounts",ALL,"authorized amount samples")
model(5,"normalized_text","original_text words length url_count amount_count identifier_count urgency_count secrecy_count credentials_count send_count threat_count",TEXT)
model(6,"normalized_text language_hint","original_text scripts mixed_script language",TEXT)
model(7,"payload_type","uri_scheme authority uri_path recipient_identifier amount_minor_units currency merchant_category conflicts duplicates unknown_parameters invalid_encoding nested_url parse_warnings missing_recipient",QR)
model(8,"url_text hostname","url_scheme port path_length query_length ip_host has_userinfo unicode_host punycode url_length known_shortener domain redirects",ALL,"optional public suffix data and redirect evidence")
model(9,"recipient_identifier","claimed_sender sender organization claimed_recipient_name expected_recipient issuer hostname merchant trusted_identity",ALL,"trusted identity")
model(10,"source captured_at sequence_amounts","sequence_number repeat_count event_gap channel_changes recipient_changes action_changes purpose_changes",ALL,"authorized sequence")
model(11,"recipient_identifier reputation","handle history evidence_time evidence_source reliability",ALL,"authorized reputation")
model(12,"claimed_payment_status amount_minor_units","expected_amount_minor_units transaction_reference claimed_recipient_name expected_recipient dates times missing_reference conflicting_amount bank_confirmation",DOC,"merchant or bank confirmation")
model(13,"issuer invoice_number amount_minor_units","expected_amount_minor_units invoice_purpose payment_purpose claimed_recipient_name recipient_identifier signature_marker signature_format issuer_key",(*DOC,"manual_payment"),"issuer keys and signed document")
model(14,"normalized_text language","recognition_available transcription_confidence urgency_count secrecy_count credentials_count threat_count remote_access_count organization instructions amounts identifiers",("voice_transcript",))


def define(names, kind="string", inputs=ALL, method="parse"):
    for name in names.split():
        targets = [k for k,m in MODELS.items() if name in m["required"]+m["optional"]]
        if name.endswith(("_count","_spans")) and name.rsplit("_",1)[0] in PHRASES:
            targets = sorted(set(targets + ["3.1","3.5","3.6","3.14"]))
        REGISTRY[name] = dict(type=kind, inputs=inputs, method=method, version="1.0",
                              provenance="source_reference", missing="omit and list", models=targets)


define("source language captured_at origin corrected_from expected_recipient payment_purpose requested_action familiarity purpose_description details claimed_sender",method="declaration")
define("expected_amount_minor_units","integer",method="declaration")
define("instruction_amount","integer",("manual_payment",),"exact_minor_units")
define("instruction_recipient","string",("manual_payment",))
define("intent","string",("manual_payment",),"declaration")
define("recipient_identifier local_part handle currency claimed_recipient_name note transaction_reference")
define("syntax_valid","boolean")
define("amount_minor_units","integer",method="exact_minor_units")
define("payload_type authority uri_scheme uri_path transaction_id merchant_category","string",QR)
define("parameter_count","integer",QR)
define("nested_url invalid_encoding","boolean",QR)
define("duplicates conflicts unknown_parameters recipient_candidates parse_warnings","structured",QR)
define("original_text normalized_text language_hint organization sender instructions","string",TEXT,"unicode_text")
define("length amount_count identifier_count url_count","integer",TEXT)
define("mixed_script","boolean",TEXT)
define("words scripts urls identifiers phones references amounts dates times","structured",TEXT)
define("url_text hostname url_scheme")
define("port path_length query_length url_length","integer")
define("ip_host has_userinfo unicode_host punycode known_shortener","boolean")
define("claimed_payment_status merchant payment_app issuer invoice_number invoice_date due_date invoice_purpose tax masked_transaction_reference","string",DOC)
define("statuses","structured",DOC)
define("missing_recipient","boolean",(*DOC,*QR))
define("conflicting_status conflicting_amount duplicate_reference timestamp_available missing_reference missing_amount missing_status signature_marker amount_mismatch recipient_mismatch","boolean",DOC)
define("recognition_available","boolean",("voice_transcript",),"declaration")
define("transcription_confidence","decimal",("voice_transcript",),"recognizer")
for phrase in PHRASES:
    define(phrase+"_count","integer",TEXT,"phrase_matches")
    define(phrase+"_spans","structured",TEXT,"unicode_offsets")
define("history user_history_available recipient_history_available","boolean",ALL,"authorized_context")
define("first_seen last_seen","string",ALL,"authorized_context")
define("prior_count successful_count sample_count sequence_number repeat_count event_gap channel_changes recipient_changes action_changes purpose_changes","integer",ALL,"authorized_context")
define("amount_history sequence_amounts","structured",ALL,"authorized_context")
define("domain","string",ALL,"public_suffix")
define("evidence_source evidence_time signature_format","string",ALL,"authorized_context")
define("reliability","decimal",ALL,"authorized_context")
for entry in MODELS.values():
    for field in entry["required"] + entry["optional"]:
        if field not in REGISTRY:
            define(field,"structured",entry["inputs"],"authorized_context")


# Additional observations shared by multiple consumers. Keep dependency-only
# fields out of this map so absence never becomes an inferred reputation.
for fields, destinations in [
    ("origin corrected_from", range(1,15)),
    ("note purpose_description", (1,2,5,6,7,12,13)),
    ("local_part syntax_valid", (3,7,9,11)),
    ("parameter_count transaction_id recipient_candidates", (7,)),
    ("phones references identifiers urls amounts", (2,5,6,9,12,13,14)),
    ("payment_app statuses missing_amount missing_recipient missing_status conflicting_status duplicate_reference timestamp_available masked_transaction_reference", (12,)),
    ("amount_mismatch recipient_mismatch", (2,12,13)),
    ("invoice_date due_date tax", (13,)),
]:
    for field in fields.split():
        for destination in destinations:
            key = f"3.{destination}"
            if key not in REGISTRY[field]["models"]:
                REGISTRY[field]["models"].append(key)
for field, definition in REGISTRY.items():
    for key in definition["models"]:
        entry = MODELS[key]
        if field not in entry["required"] and field not in entry["optional"]:
            entry["optional"].append(field)
