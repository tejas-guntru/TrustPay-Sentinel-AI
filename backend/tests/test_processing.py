import pytest
from fastapi.testclient import TestClient
from app.contracts.inputs import InputEnvelope
from app.contracts.model_input import ModelInput
from app.main import create_app
from app.processing.pipeline import process
from app.processing.registry import MODELS, REGISTRY
from app.processing.extract import identifier, minor, qr, url
from .test_contracts import PAYLOADS_DATA
from .contract_data import sample


def envelope(kind, payload, **context):
    source = payload.get("source_channel","manual")
    return InputEnvelope.model_validate(dict(sample("request"),input_type=kind, payload=payload,
        input_source=source,context=dict(source=source,**context),language=payload.get("language","en")))


def values(env):
    result = process(env)
    ModelInput.model_validate_json(result.model_dump_json())
    result.check_evidence([f.source_reference for f in result.extracted_features.features])
    return {f.feature_name:f.feature_value for f in result.extracted_features.features}


@pytest.mark.parametrize("kind", PAYLOADS_DATA)
def test_routes(kind, settings):
    env = envelope(kind,PAYLOADS_DATA[kind])
    assert values(env)["source"] == env.input_source
    with TestClient(create_app(settings)) as client:
        response = client.post("/api/analyze",json=env.model_dump(mode="json",exclude_none=True))
        assert response.status_code == 501, response.text
        assert response.json()["assessment"] is None
        assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_manual():
    data = values(envelope("manual_payment",dict(PAYLOADS_DATA["manual_payment"],amount_minor_units=150000,
        intent="receive",upi_id="Demo@Unknown"), requested_action="send",payment_purpose="refund"))
    assert data["intent"]=="receive" and data["requested_action"]=="send"
    assert data["amount_minor_units"]==150000 and data["handle"]=="Unknown"
    assert "history" not in data and "reputation" not in data


@pytest.mark.parametrize("invalid",["a@@b","a..b@c","a@b-","a@","x y@z","x@z\n","x"*102+"@a"])
def test_invalid_id(invalid):
    with pytest.raises(ValueError):
        identifier(invalid)


@pytest.mark.parametrize("invalid",["0","-1","1.123","1e3","1,500","1000001","12."])
def test_invalid_amount(invalid):
    with pytest.raises(ValueError):
        minor(invalid)


@pytest.mark.parametrize("text,language",[
    ("Pay INR 500 immediately to receive your refund.","en"),
    ("మీ రీఫండ్ పొందడానికి వెంటనే 500 రూపాయలు పంపండి.","te"),
    ("अपना रिफंड पाने के लिए तुरंत 500 रुपये भेजें।","hi"),
    ("Pay వెంటనే रिफंड INR 500","mixed")])
def test_language(text,language):
    data=values(envelope("sms",dict(source_channel="sms",sanitized_text=text,language="en")))
    assert data["language_hint"]==language and data["original_text"]==text
    assert data["send_count"] and data["urgency_count"] and data["refund_count"]
    assert data["amount_minor_units"]==50000


@pytest.mark.parametrize("raw",["OTP 123456","UPI PIN 1234","a\x00b","password private","%4fTP%201234",
    "1234 5678 9012 3456","x"*501,"","https://example.invalid?token=demo"])
def test_privacy(raw):
    with pytest.raises(ValueError):
        envelope("voice_transcript",dict(sanitized_transcript=raw,consent_reference="demo",language="en"))


def test_transcript():
    env=envelope("voice_transcript",dict(sanitized_transcript="They asked for my OTP. Send a refund immediately",
                 consent_reference="demo",language="en"))
    data=values(env)
    assert data["credentials_count"]==1 and data["send_count"]==1
    assert "transcription_confidence" not in data and not data["recognition_available"]


@pytest.mark.parametrize("uri,warning",[
    ("upi://pay?pa=x@y&am=1500&am=20","CONFLICTING_PARAMETERS"),
    ("upi://pay?pa=x@y&pa=x@y","DUPLICATE_PARAMETERS"),
    ("upi://pay?pa=%ZZ","INVALID_ENCODING"),("upi://pay?am=1","MISSING_RECIPIENT"),
    ("upi://pay?pa=x@y&cu=USD","UNSUPPORTED_CURRENCY"),
    ("upi://other/path?pa=x@y","UNEXPECTED_AUTHORITY_PATH"),
    ("upi://pay?pa=x@y&u=https%3A%2F%2Fexample.invalid","NESTED_URL"),
    ("custom:opaque","UNEXPECTED_SCHEME"),("upi://pay?pa=x@y&am=0","INVALID_AMOUNT")])
def test_uri_warnings(uri,warning):
    output=process(envelope("qr_code",dict(decoded_content=uri)))
    assert warning in output.extracted_features.warnings
    if warning=="CONFLICTING_PARAMETERS":
        assert "amount_minor_units" in output.extracted_features.missing_features


def test_uri():
    data=values(envelope("qr_code",dict(decoded_content="upi://pay?pa=demo%40example&pn=Demo&am=1500&cu=INR&tn=Refund")))
    assert data["amount_minor_units"]==150000 and data["recipient_identifier"]=="demo@example"
    assert data["claimed_recipient_name"]=="Demo"
    assert qr("https://example.invalid",[])["payload_type"]=="url"


def test_urls(monkeypatch):
    import socket
    monkeypatch.setattr(socket,"getaddrinfo",lambda *a:pytest.fail("Network lookup"))
    data=url("https://127.0.0.1:443/example?a=1")
    assert data["ip_host"] and data["port"]==443
    data=values(envelope("scam_message",dict(sanitized_text="Pay test@merchant at https://example.invalid",
                  source_channel="manual",language="en")))
    assert data["hostname"]=="example.invalid" and data["recipient_identifier"]=="test@merchant"


def test_receipt():
    env=envelope("screenshot",dict(sanitized_extracted_text="Payment Successful\nINR 2500\nReference: DEMO-ABC\nRecipient: Demo Store",
        evidence_reference="example"),origin="ocr")
    data=values(env)
    assert data["amount_minor_units"]==250000 and data["transaction_reference"]=="DEMO-ABC"
    assert data["claimed_payment_status"]=="success" and "bank_confirmation" not in data
    assert all(e.verification_status=="unverified" for e in process(env).available_evidence)


def test_inconsistent():
    data=values(envelope("screenshot",dict(sanitized_extracted_text="INR 1 INR 2",evidence_reference="example")))
    assert data["conflicting_amount"] and data["missing_reference"] and data["missing_status"]
    assert "amount_minor_units" not in data


def test_invoice():
    env=envelope("invoice",dict(extracted_fields={"description":"Issuer: Demo Store\nInvoice: INV-A\nTotal INR 1500"},
        evidence_reference="fixture"),expected_amount_minor_units=100000,origin="document")
    data=values(env)
    assert data["amount_mismatch"] and data["amount_minor_units"]==150000
    assert data["expected_amount_minor_units"]==100000 and data["invoice_number"]=="INV-A"


@pytest.mark.parametrize("index",range(1,15))
def test_model_registry(index):
    model=MODELS[f"3.{index}"]
    assert model["inputs"] and model["required"]
    for key in model["required"]+model["optional"]:
        assert f"3.{index}" in REGISTRY[key]["models"]
        assert REGISTRY[key]["version"] and REGISTRY[key]["provenance"]


def test_authorized_context_only():
    from app.processing.history import AuthorizedHistory
    env=envelope("manual_payment",PAYLOADS_DATA["manual_payment"])
    history=AuthorizedHistory(source="synthetic_fixture",evidence_reference="synthetic",
        events=[dict(when="2025-01-01T00:00:00Z",recipient="demo@example",amount_minor_units=15050,channel="sms")])
    result=process(env,history=history)
    data={f.feature_name:f.feature_value for f in result.extracted_features.features}
    assert data["prior_count"]==1 and data["repeat_count"]==1 and data["sequence_number"]==2
    assert data["amount_history"].values==[15050] and "successful_count" not in data
    assert "history" not in values(env)
    with pytest.raises(ValueError):
        InputEnvelope.model_validate(dict(env.model_dump(),history=history))


def test_shared_conflicting_qr():
    output=process(InputEnvelope.model_validate(sample("qr_conflict")))
    assert "CONFLICTING_PARAMETERS" in output.extracted_features.warnings


def test_both_instructions():
    data=values(envelope("manual_payment",dict(PAYLOADS_DATA["manual_payment"],
        note="Send INR 500 to other@demo"),expected_amount_minor_units=10000))
    assert data["instruction_recipient"]=="other@demo" and data["recipient_identifier"]=="demo@example"
    assert data["instruction_amount"]==50000 and data["amount_minor_units"]==15050


def test_corrected_receipt():
    env=envelope("payment_receipt",dict(PAYLOADS_DATA["payment_receipt"],
        sanitized_extracted_text="Failed INR 3"),origin="user_corrected",corrected_from="ocr")
    data=values(env)
    assert data["conflicting_amount"] and data["conflicting_status"]
    assert data["origin"]=="user_corrected" and data["corrected_from"]=="ocr"


def test_all_inputs_ephemeral(migrated,settings,capsys):
    from sqlalchemy import select, func
    from app.database.base import Base
    with TestClient(create_app(settings)) as client:
        for kind,payload in PAYLOADS_DATA.items():
            env=envelope(kind,payload,details="private-marker")
            response=client.post("/api/analyze",json=env.model_dump(mode="json",exclude_none=True))
            assert response.status_code==501 and "private-marker" not in response.text
    logs=capsys.readouterr().err
    assert "private-marker" not in logs and "feature_count" in logs
    with migrated.connect() as conn:
        assert all(conn.scalar(select(func.count()).select_from(t))==0 for t in Base.metadata.sorted_tables)


def test_expected_corrections():
    with pytest.raises(ValueError):
        envelope("voice_transcript",dict(sanitized_transcript="corrected",consent_reference="test",
            language="en",transcription_confidence=0.5),origin="user_corrected",corrected_from="speech")


@pytest.mark.parametrize("kind",PAYLOADS_DATA)
def test_consumers(kind):
    from app.processing.pipeline import for_model
    prepared=process(envelope(kind,PAYLOADS_DATA[kind]))
    assert all(s["models"] for s in REGISTRY.values())
    for model_id,model in MODELS.items():
        projection=for_model(prepared,model_id)
        assert projection["applicable"]==(kind in model["inputs"])
        assert set(model["required"]) <= set(projection["features"]) | set(projection["missing_required"])
        assert all(f.feature_type==REGISTRY[k]["type"] for k,f in projection["features"].items())
