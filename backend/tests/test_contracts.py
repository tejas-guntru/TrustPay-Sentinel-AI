import pytest
from pydantic import ValidationError

from app.contracts.inputs import InputEnvelope, PAYLOADS, NormalizedInput
from app.contracts.features import ExtractedFeature, ExtractedFeatureSet
from app.contracts.evidence import EvidenceReference
from app.contracts.model_input import ModelInput
from .contract_data import sample

MESSAGE = dict(sanitized_text="Synthetic message",source_channel="sms",language="en")
PAYLOADS_DATA = {
    "manual_payment":sample("request")["payload"],
    "upi_id":{"identifier":"demo@example"},
    "upi_link":{"link_text":"upi://pay?pa=demo@example","source_channel":"manual"},
    "qr_code":{"decoded_content":"demo@example"},
    "sms":MESSAGE, "scam_message":MESSAGE,
    "screenshot":{"sanitized_extracted_text":"Synthetic text","evidence_reference":"fixture"},
    "invoice":{"extracted_fields":{"description":"Synthetic invoice"},"amount_minor_units":1,
               "currency":"INR","evidence_reference":"fixture"},
    "payment_receipt":{"masked_transaction_reference":"***abc","claimed_amount_minor_units":1,
        "currency":"INR","claimed_payment_status":"successful","evidence_reference":"fixture",
        "verification_provenance":"user_reported"},
    "voice_transcript":{"sanitized_transcript":"Synthetic","language":"en","consent_reference":"fixture"},
    "url":{"url_text":"https://example.invalid","source_channel":"manual"},
}


@pytest.mark.parametrize("kind",list(PAYLOADS))
def test_payload(kind):
    data = PAYLOADS_DATA[kind]
    source = data.get("source_channel","manual")
    env = dict(sample("request"),input_type=kind,payload=data,input_source=source,context={"source":source})
    assert type(InputEnvelope.model_validate(env).payload) is PAYLOADS[kind]
    with pytest.raises(ValidationError):
        InputEnvelope.model_validate(dict(env,payload={**data,"password":"private-marker"}))
    with pytest.raises(ValidationError):
        InputEnvelope.model_validate(dict(env,input_type="url" if kind!="url" else "manual_payment"))


def feature(kind,value):
    return ExtractedFeature(feature_name="fixture",feature_type=kind,feature_value=value,
        extraction_method="fixture",extractor_version="v1",confidence=None,source_reference="example",
        extracted_at=sample("request")["captured_at"])


@pytest.mark.parametrize("kind,value",[("integer",0),("decimal",0.25),("string","fixture"),
                                       ("boolean",False),("structured",{"label":"test","values":[False,2]})])
def test_feature(kind,value):
    assert feature(kind,value).feature_type == kind


@pytest.mark.parametrize("kind,value",[("integer",True),("integer",2**64),("decimal",float("nan")),
    ("decimal",float("inf")),("boolean",None),("structured",{"label":"test","values":[0]*17})])
def test_invalid_feature(kind,value):
    with pytest.raises(ValidationError):
        feature(kind,value)


def test_model_context():
    norm=NormalizedInput(input_type="manual_payment",input_reference="example",normalization_version="v1",
        normalized_fields=None,validation_status="missing",validation_errors=[],
        source_metadata={"source":"manual"},normalized_at=sample("request")["captured_at"])
    features=ExtractedFeatureSet(input_reference="example",feature_schema_version="v1",features=[],
        missing_features=["fixture"],warnings=[],extraction_status="partial")
    assert features.features == [] and norm.normalized_fields is None
    with pytest.raises(ValidationError):
        ExtractedFeatureSet.model_validate(dict(features.model_dump(),features=[feature("integer",0)]))
    model=ModelInput(analysis_reference="session",input_reference="example",normalized_input=norm,
        extracted_features=features,available_evidence=[sample("evidence")],requested_language="en",model_context={})
    model.check_evidence(["fixture"])
    with pytest.raises(ValueError):
        model.check_evidence(["other"])
    for patch in ({"input_reference":"other"},{"model_context":{"user_id":"private"}}):
        with pytest.raises(ValidationError):
            ModelInput.model_validate({**model.model_dump(mode="json"),**patch})


def test_provenance():
    data=sample("evidence")
    EvidenceReference.model_validate(data)
    for patch in (dict(verification_status="externally_verified"),dict(source_reference="https://example.invalid"),
                  dict(sanitized_description="file:///tmp/private"),dict(confidence=-1)):
        with pytest.raises(ValidationError):
            EvidenceReference.model_validate({**data,**patch})
    EvidenceReference.model_validate(dict(data,source_type="authorized_external",verification_status="externally_verified"))



def test_nested_input_restrictions():
    from app.contracts.inputs import PaymentReceipt, VoiceTranscript
    with pytest.raises(ValidationError):
        PaymentReceipt.model_validate(dict(PAYLOADS_DATA["payment_receipt"],verification_provenance="authorized_external"))
    with pytest.raises(ValidationError):
        VoiceTranscript.model_validate(dict(PAYLOADS_DATA["voice_transcript"],consent_reference=None))
