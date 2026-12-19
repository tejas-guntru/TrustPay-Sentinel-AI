from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, func

from app.database.base import Base
from app.main import create_app
from app.schemas.analysis import AnalysisRequest

URL = "/api/analyze"
PAYMENT = dict(schema_version="0.1", client_request_id="synthetic-request-001",
               input_type="manual_payment", upi_id="demo@example", amount_minor_units=15050,
               currency="INR", note="Refund verification", intent="receive",
               context={"source": "manual"}, language="en", client_version="0.2.0")


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as api:
        yield api


def test_unavailable(client, migrated):
    response = client.post(URL, json=PAYMENT, headers={"X-Request-ID": "untrusted"})
    assert response.status_code == 501
    rid = response.headers["X-Request-ID"]
    assert UUID(rid).version == 4
    assert response.json() == dict(schema_version="0.1", request_id=rid,
        status="analysis_unavailable", analysis_source="backend", risk_score=None,
        confidence=None, risk_level="unknown", reasons=[],
        recommended_action="insufficient_information",
        message="Request validated. Backend fraud detection is not yet available.")
    assert client.post(URL, json=PAYMENT).headers["X-Request-ID"] != rid
    with migrated.connect() as conn:
        for table in Base.metadata.sorted_tables:
            assert conn.scalar(select(func.count()).select_from(table)) == 0


@pytest.mark.parametrize("field,value", [
    ("upi_id", "invalid"), ("input_type", "qr_code"), ("currency", "USD"),
    ("amount_minor_units", -1), ("amount_minor_units", 0), ("amount_minor_units", True),
    ("amount_minor_units", "1"), ("amount_minor_units", 2**64),
    ("amount_minor_units", 1.5), ("amount", "150.50"), ("note", "x"*501),
    ("user_id", "synthetic"), ("context", {"source":"manual", "body":"private-marker"}),
    ("note", "OTP 123456"), ("note","OTP123456"), ("note","account number 000000000"), ("note", "UPI PIN 1234"), ("note","password private-marker"),
    ("note","0000 0000 0000 0000"), ("client_request_id","bad id"), ("schema_version","1"),
])
def test_invalid(client, field, value, capsys):
    r = client.post(URL, json={**PAYMENT, field:value})
    assert r.status_code == 422
    assert r.json() == {"detail":"Check input fields and remove sensitive information",
                        "request_id":r.headers["X-Request-ID"]}
    assert "private-marker" not in r.text + capsys.readouterr().err


@pytest.mark.parametrize("amount", ["1.001", "1e3", "-1", "NaN", "1000001", "1.", ".01"])
def test_bad_legacy(client, amount):
    data = PAYMENT.copy()
    del data["amount_minor_units"]
    assert client.post(URL, json=dict(data, amount=amount)).status_code == 422


def test_legacy(client):
    import json
    data = PAYMENT.copy()
    del data["amount_minor_units"]
    data["amount"] = "150.50"
    assert AnalysisRequest.model_validate(data).amount_minor_units == 15050
    raw = json.dumps(data).replace('"150.50"', '150.50')
    assert client.post(URL, content=raw, headers={"content-type":"application/json"}).status_code == 501


def test_limits(client):
    assert client.post(URL, json={}).status_code == 422
    headers = {"content-type":"application/json"}
    assert client.post(URL, content=b"{", headers=headers).status_code == 400
    assert client.post(URL, content=b'{"x":1,"x":2}', headers=headers).status_code == 400
    assert client.post(URL, content=b"{}", headers={"content-type":"text/plain"}).status_code == 415
    assert client.post(URL, content=iter([b"x"*4096,b"y"*4097]), headers=headers).status_code == 413
