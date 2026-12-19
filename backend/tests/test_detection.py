import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from app.main import create_app
from app.detection_models.classifiers import purpose
from app.detection_models.runner import Support, Engine, ENGINES, run, Review
from app.detection_models.demo import scenario, prepare
from app.processing.pipeline import process
from .test_processing import envelope, PAYLOADS_DATA
from .contract_data import sample


@pytest.mark.parametrize("number,expected", enumerate([
    "FAMILIAR","UNFAMILIAR","FAMILIAR","FAMILIAR","UNFAMILIAR_PATTERN",
    "UNFAMILIAR_PATTERN","PARTIALLY_FAMILIAR","UNFAMILIAR","FAMILIAR","KNOWN_SCAM_PATTERN"
],71))
def test_familiarity(number, expected):
    result = ENGINES["3.3"].predict(*scenario(number))
    assert result.classification == expected
    if number in (75,76):
        assert result.observations["relationship_status"] == "FAMILIAR"


def test_history_quality():
    p, ctx = scenario(71)
    ctx.history.events.append(ctx.history.events[-1])
    ctx.device_changed = ctx.location_changed = True
    result = ENGINES["3.3"].predict(p, ctx)
    assert result.classification == "UNFAMILIAR_PATTERN"
    assert result.observations["prior_count"] == 6


def test_missing_is_not_empty():
    for key in ("3.3","3.4","3.11","graph","cluster","history","account"):
        output = ENGINES[key].predict(prepare())
        assert output.classification is None and output.risk_score is None
    with pytest.raises(ValueError):
        Support(verified_empty=True)


@pytest.mark.parametrize("kind", PAYLOADS_DATA)
def test_runner(kind):
    p = process(envelope(kind, PAYLOADS_DATA[kind]))
    results = run(p)
    assert len(results) == 20
    for item in results:
        assert item.execution_status != "failed", item
        assert item.confidence is None


def test_isolation_and_cancel(monkeypatch):
    original = Engine.predict
    def broken(self,*args):
        if self.model_id == "3.3":
            raise RuntimeError("private")
        return original(self,*args)
    monkeypatch.setattr(Engine,"predict",broken)
    results = run(prepare())
    assert results[2].execution_status == "failed"
    assert "private" not in results[2].model_dump_json()
    assert results[-1].execution_status != "failed"
    def cancel():
        raise TimeoutError
    with pytest.raises(TimeoutError):
        run(prepare(), checkpoint=cancel)


@pytest.mark.parametrize("content", [b"receipt", b"changed"])
def test_signature(content):
    key = Ed25519PrivateKey.generate()
    support = Support(source="synthetic_fixture",signed=(key.public_key(),content,key.sign(b"receipt")))
    assert purpose({},support)[2]["signature_valid"] == (content == b"receipt")


def test_review(settings):
    with TestClient(create_app(settings.model_copy(update={"environment":"development"}))) as client:
        body = sample("request")
        headers = {"X-TrustPay-Review":"3"}
        assert client.post("/api/analyze",json=body).status_code == 501
        response = client.post("/api/analyze",json=body,headers=headers)
        assert response.status_code == 200
        data = Review.model_validate_json(response.content)
        assert data.assessment is None and len(data.model_outputs) == 20
        assert client.post("/api/analyze",json=dict(body,history=[]),headers=headers).status_code == 422


def test_future_history():
    from app.detection_models.demo import NOW
    p, ctx = scenario(71)
    ctx.history.events[-1] = ctx.history.events[-1].model_copy(update={"when":NOW})
    assert ENGINES["3.3"].predict(p,ctx).execution_status == "insufficient_evidence"


def test_receipt_needs_reference_and_amount():
    from app.detection_models.classifiers import security
    ctx = Support(source="synthetic_fixture", confirmation={"amount_minor_units":100})
    assert security("3.12",dict(amount_minor_units=100, transaction_reference="demo"),ctx)[0]=="PAYMENT_UNVERIFIED"


def test_edge_signals():
    from .evaluate_workbook import CASES, edge
    genuine, fraudulent = CASES[130:140], CASES[140:]
    assert len(genuine)==len(fraudulent)==10
    for row in genuine:
        assert edge(row)["status"]=="BLOCKED"  # no intervention decision
    for row in fraudulent:
        assert edge(row)["flagged"], row["id"]
