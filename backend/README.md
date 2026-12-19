# TrustPay Sentinel AI backend

Phase 1, Task 1.1 provides process liveness only. The FastAPI factory in
`app/main.py` registers the routes and response models in
`app/api/routes/health.py`. Middleware assigns a fresh UUID to each request,
returns it in `X-Request-ID` and converts unexpected handler errors to a
generic HTTP 500. FastAPI handles HTTP errors such as 404.

## Windows PowerShell

For a new checkout, install Python 3.12 and run from the repository root.

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

From backend, run the tests and start the local server.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Stop with Ctrl+C. Keep access logging disabled to avoid recording URLs
and query strings. Application logs from `app/core/logging.py` contain only
timestamp, level, event, request ID, status code and environment.

## Configuration

Defaults work without a file. Optionally copy .env.example to .env in
backend and restart after edits. Process variables override .env through
`app/core/config.py`. Keep local settings out of Git.

| Variable | Default | Accepted values |
| --- | --- | --- |
| ENVIRONMENT | production | development, test or production log label |
| LOG_LEVEL | INFO | DEBUG, INFO, WARNING or ERROR |
| CORS_ORIGINS | [] | JSON array of exact origins, e.g. ["http://localhost:5173"] |

Cross-origin browser reads are disabled by default in every environment.
Only GET is allowed by CORS. Wildcards and credentialed CORS are disabled.

## Local API

Open [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json).

| GET path | HTTP 200 response |
| --- | --- |
| / | `{"application":"TrustPay Sentinel AI","status":"running"}` |
| /api/health | `{"status":"healthy","service":"trustpay-backend","version":"0.1.0"}` |

## Scope and Android compatibility

The root README describes a planned React client. The current Java Android
app defaults to its local RiskEngine. Its optional HTTP mode targets port
8000 on 10.0.2.2 or 127.0.0.1 and posts upi_id, amount, note, intent and
context to /api/analyze. That endpoint is unavailable in this phase.
There is no authentication, persistence, prediction or dependency readiness
check. The database, detection_models, schemas, services and security
packages are reserved for future work.
