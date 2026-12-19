import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select

from app.main import create_app
from app.contracts.inputs import InputEnvelope
from app.contracts.responses import AnalysisResponse
from app.contracts.errors import ApiError
from app.contracts.generate import ROOT, artifacts, encode
from app.database.base import Base
from app.services.contract_adapter import adapt
from .contract_data import sample

URL="/api/analyze"


@pytest.fixture
def api(settings):
    with TestClient(create_app(settings)) as client:
        yield client


def test_drift():
    for path,data in artifacts():
        assert path.read_text(encoding="utf-8")==encode(data), path


def test_versions(api,migrated):
    legacy=sample("legacy")
    current=sample("request")
    assert adapt(legacy).model_dump(mode="json",exclude_none=True)=={
        k:v for k,v in current.items() if k!="captured_at"}
    for data in (legacy,current,sample("android_request")):
        r=api.post(URL,json=data)
        assert r.status_code==501
        assert r.json()["schema_version"]==data["schema_version"]
        assert r.headers["X-Request-ID"]==r.json()["request_id"]
        if data["schema_version"]=="1.0":
            result=AnalysisResponse.model_validate(r.json())
            assert result.processing_time_ms>=0 and result.assessment is None
            assert result.client_request_id==data["client_request_id"]
        else:
            assert r.json()["risk_score"] is None
    with migrated.connect() as db:
        assert all(db.scalar(select(func.count()).select_from(t))==0 for t in Base.metadata.sorted_tables)


@pytest.mark.parametrize("name",["invalid_version","invalid_enum","invalid_amount"])
def test_shared_invalid(name,api):
    with pytest.raises(ValidationError):
        InputEnvelope.model_validate(sample(name))
    r=api.post(URL,json=sample(name))
    assert r.status_code==422
    ApiError.model_validate(r.json())


@pytest.mark.parametrize("patch",[
    {"user_id":"private-marker"},{"context":{"source":"sms"}},{"input_type":"invoice"},
    {"context":{"source":"manual","body":"private-marker"}},{"captured_at":"yesterday"},
    {"payload":dict(sample("request")["payload"],note="OTP 123456 private-marker")},
    {"payload":dict(sample("request")["payload"],upi_id="invalid")},
    {"payload":dict(sample("request")["payload"],amount_minor_units=2**64)},
    {"payload":dict(sample("request")["payload"],amount_minor_units=True)},
    {"payload":dict(sample("request")["payload"],amount="1.00")},
    {"payload":dict(sample("request")["payload"],note="x"*501)},
    {"payload":dict(sample("request")["payload"],note="private-marker",password="private-marker")}])
def test_validation(patch,api,capsys):
    r=api.post(URL,json={**sample("request"),**patch})
    assert r.status_code==422
    error=ApiError.model_validate(r.json())
    assert error.retryable is False and error.request_id==r.headers["X-Request-ID"]
    if "input_type" in patch:
        assert error.error_code=="UNSUPPORTED_INPUT"
    assert "private-marker" not in r.text+capsys.readouterr().err


@pytest.mark.parametrize("raw,code",[
    ('{"x":NaN}',400),('{"x":Infinity}',400),('{"x":{"a":1,"a":2}}',400),
    ('['*10+']'*10,400),(' '*8193,413)])
def test_limits(raw,code,api):
    r=api.post(URL,content=raw,headers={"Content-Type":"application/json"})
    assert r.status_code==code
    ApiError.model_validate(r.json())


def test_openapi(api):
    op=api.get("/openapi.json").json()["paths"][URL]["post"]
    assert len(op["requestBody"]["content"]["application/json"]["schema"]["oneOf"])==2
    assert "422" in op["responses"]


def test_android_serializer_snapshot():
    # A checked-in JVM output keeps Python-only runs independent of Gradle.
    current = ROOT.parent / "android/app/build/contracts/android-request.json"
    saved = InputEnvelope.model_validate(sample("android_request"))
    if current.exists():
        actual = InputEnvelope.model_validate_json(current.read_text(encoding="utf-8"))
        volatile = {"client_request_id","captured_at"}
        assert actual.captured_at and actual.model_dump(exclude=volatile)==saved.model_dump(exclude=volatile)
