from uuid import UUID

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

client = TestClient(create_app(Settings(cors_origins=[])))


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"application": "TrustPay Sentinel AI", "status": "running"}


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "status": "healthy", "service": "trustpay-backend", "version": "0.1.0"
    }


def test_request_ids():
    ids = [UUID(client.get(path).headers["X-Request-ID"]) for path in ("/", "/api/health")]
    assert all(value.version == 4 for value in ids)
    assert ids[0] != ids[1]


def test_unknown():
    response = client.get("/missing")
    assert response.status_code == 404
    assert response.json()["message"] == "Not Found"
    assert response.json()["error_code"] == "RESOURCE_NOT_FOUND"
    assert "X-Request-ID" in response.headers


def test_error(capsys):
    local = TestClient(create_app(Settings()))

    @local.app.get("/fail")
    async def fail():
        raise RuntimeError("private-marker")

    response = local.get("/fail?note=private-marker")
    assert response.status_code == 500
    assert response.json()["message"] == "Internal server error"
    assert response.json()["error_code"] == "INTERNAL_ERROR"
    logs = capsys.readouterr().err
    assert response.headers["X-Request-ID"] in logs
    assert "private-marker" not in logs


def test_cors():
    origin = "https://example.org"
    headers = {"Origin": origin}
    assert "access-control-allow-origin" not in client.get("/", headers=headers).headers
    allowed = TestClient(create_app(Settings(cors_origins=[origin])))
    assert allowed.get("/", headers=headers).headers["access-control-allow-origin"] == origin


def test_docs():
    assert client.get("/docs").status_code == 200
    assert set(client.get("/openapi.json").json()["paths"]) == {"/", "/api/health", "/api/ready", "/api/analyze"}
