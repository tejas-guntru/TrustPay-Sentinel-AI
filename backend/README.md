# TrustPay Sentinel AI backend

Phase 1, Task 1.3 adds a validation-only Android gateway to the existing storage and readiness foundation. The FastAPI factory in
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
| /api/ready | `{"status":"ready","database":"connected","schema":"current"}` |

## Database setup

Use Python 3.12 for the SQLite transaction settings. Local runs default to
`DATABASE_URL=sqlite:///./trustpay.db`. Relative paths resolve under backend,
even if the working directory changes. The ignored .env file can override it.
Startup never creates or migrates tables. A SQLite connection may create
an empty file. File databases use NullPool, in-memory tests use StaticPool,
and every SQLite connection enables foreign keys.

### SQLite and PowerShell

After installing requirements, run these commands from the project machine.
The first line selecting SQLite overrides DATABASE_URL for this shell.

```powershell
Set-Location 'C:\Users\tallu\TrustPay-Sentinel-AI\backend'
$env:DATABASE_URL = 'sqlite:///./trustpay.db'
$py = '.\.venv\Scripts\python.exe'
& $py -m alembic upgrade head
& $py -m alembic current
& $py -m alembic history
& $py -m alembic check
& $py -m pytest -q
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another shell run `Invoke-RestMethod http://127.0.0.1:8000/api/ready`.
Liveness is independent of database availability. Readiness returns 503
on a connection failure, missing tables or a missing or stale version.
It checks the Alembic head and table names, not every constraint. Run
Alembic check during migration review and review CHECK constraints manually.

The initial revision is `0001_foundation`. The following optional exercise
drops all application tables. Use only this new disposable file, in a separate
PowerShell window from backend. The migration test automates the same sequence.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:DATABASE_URL = 'sqlite:///' + (Join-Path $env:TEMP ((New-Guid).Guid + '.db'))
& $py -m alembic upgrade head
& $py -m alembic downgrade base
& $py -m alembic upgrade head
```

### PostgreSQL

Provision a dedicated database and a migration role with schema DDL rights.
Install the same requirements. Inject DATABASE_URL through a secret manager
or ignored .env using the form
`postgresql+psycopg://ROLE@HOST:5432/DBNAME?sslmode=verify-full`.
Provide the CA and credentials through the PostgreSQL client configuration.
Use a fresh shell without a SQLite override. From backend run
`.\.venv\Scripts\python.exe -m alembic upgrade head`, then current and check.
Use a separate least-privilege runtime role with access to the version table.
The engine uses Psycopg 3, a pre-ping queue pool and a five-second connect timeout.
Offline `alembic upgrade head --sql` targets PostgreSQL. Runtime verification
against PostgreSQL is pending. The automated database suite uses temporary SQLite files.

### Storage design

SQLAlchemy 2 mappings live in app/database/models. Portable UUID keys,
UTC-aware timestamps, constrained string enums and JSON work across dialects.
Dates returned from SQLite are restored to UTC. Money is integer minor units
only. For example, INR 150.50 becomes 15050 paise. Reject floats at ingestion.
An Android double must be reconciled with a decimal or minor-unit contract
before integration. Request IDs in analysis sessions are unique UUIDs.

| Table | Responsibility |
| --- | --- |
| users | External identity, language, accessibility and role labels |
| analysis_sessions | Owner, request and lifecycle for one analysis |
| input_records | Validated input metadata with a narrow JSON allowlist |
| extracted_features | Typed JSON values, extractor provenance and confidence |
| recipients | Shared directory with a keyed identifier and mask |
| recipient_interactions | Owner and session history with amount and provenance |
| model_results | Individual executions with nullable scores and evidence IDs |
| scam_events | Observed events by owner, session, channel and optional recipient |
| graph_edges | Same-owner event links with bounded strength |
| risk_assessments | Numbered assessments unique within each session |
| interventions | Warning metadata linked to the same session and assessment |
| user_decisions | User responses linked to a warning, separate from payment outcomes |
| evidence_records | Private object keys, optional SHA-256 metadata and sizes |
| fraud_reports | Drafts and submission provenance via submission_source |
| audit_logs | Actor, request, entity, restricted metadata and optional future hashes |
| user_consents | Append a new policy-versioned record for grants, denials and revocations |

```mermaid
erDiagram
    users ||--o{ analysis_sessions : owns
    analysis_sessions ||--o{ input_records : receives
    input_records ||--o{ extracted_features : describes
    analysis_sessions ||--o{ model_results : records
    analysis_sessions ||--o{ scam_events : groups
    users ||--o{ scam_events : owns
    recipients o|--o{ scam_events : involves
    scam_events ||--o{ graph_edges : source
    scam_events ||--o{ graph_edges : target
    users ||--o{ graph_edges : owns
    users ||--o{ recipient_interactions : records
    recipients ||--o{ recipient_interactions : identifies
    analysis_sessions ||--o{ recipient_interactions : includes
    analysis_sessions ||--o{ risk_assessments : versions
    risk_assessments ||--o{ interventions : informs
    analysis_sessions ||--o{ interventions : contains
    interventions ||--o{ user_decisions : prompts
    users ||--o{ user_decisions : makes
    analysis_sessions ||--o{ user_decisions : records
    analysis_sessions ||--o{ evidence_records : references
    analysis_sessions ||--o{ fraud_reports : supports
    users ||--o{ fraud_reports : owns
    users ||--o{ audit_logs : acts
    users ||--o{ user_consents : grants
```

### Internal repositories

Use the authenticated owner from a trusted caller once authentication exists.
Never accept an arbitrary caller-supplied owner or expose ORM objects directly.
The shared recipient directory returns an ID. Only query interaction history
with the owner. Resolve lazy relationships inside the transaction.

```python
from app.database.session import transaction
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.model_repository import ModelRepository
from app.database.repositories.recipient_repository import RecipientRepository

def read_history(engine, settings, owner, session_id, recipient_id):
    with transaction(engine) as db:
        session = AnalysisRepository(db).get(owner, session_id)
        versions = ModelRepository(db).assessments(owner, session.id)
        facts = RecipientRepository(db, settings).familiarity(owner, recipient_id)
        return session.status, [v.assessment_version for v in versions], facts

def start_analysis(engine, owner, request_id, normalized):
    with transaction(engine) as db:
        repo = AnalysisRepository(db)
        session = repo.create(owner, "payment", request_id)
        repo.add_input(owner, session.id, "manual_payment", "manual", normalized)
        return session.id
```

Repositories flush, and the transaction context commits on success, rolls back
on error and closes the session. FastAPI can use Depends(get_db) from
app/database/dependencies.py. Use function scope for future writes so commit
errors occur before returning a successful response. Evidence references are
UUID strings checked by the ORM on write. Flush evidence before referencing it.
Direct SQL and bulk operations bypass ORM validation.

### Protection and retention

- Set RECIPIENT_HMAC_KEY outside Git and the database before recipient matching.
  Use a stable randomly generated secret with at least 32 bytes of entropy.
  HMAC-SHA256 includes the identifier type. UPI IDs are trimmed and case-folded.
  Rotation needs a separate re-keying plan because raw identifiers are absent.
- Keep DATABASE_ECHO=false. Parameters are hidden and production forces echo off.
  Do not log exceptions containing payloads or credentials. Never supply OTPs,
  PINs, passwords, full account or card numbers, recordings, signed URLs or raw
  bodies. Only pass sanitized text. Pattern checks cannot identify every secret.
  Extend the Pydantic allowlists deliberately before adding input formats.
- Composite keys bind session owners, both graph endpoints and warning decisions.
  Symmetric edges use sorted UUIDs. Temporal, escalation and repeated-request
  edges are directed. Evidence keys accept only letters, digits, underscores
  and hyphens. Keep storage credentials outside references.
- Only an authorized provider can supply confirmed payments. External reports
  require user_reported or authorized_integration provenance. The schema checks
  labels. It cannot verify that an integration is authorized. Reports do not
  change recipient reputation automatically.
- Foreign keys restrict parent deletion. A future deletion workflow should
  deactivate the account, review retention periods and legal holds, and remove
  or pseudonymize eligible personal data. Resolve JSON evidence links and
  dependent rows before purging. Retain required evidence and audit history
  with a minimized owner record. No automatic purge or retention schedule exists.

## Android integration (Phase 1, Task 1.3)

The Java Analyze form validates fictional inputs and either runs RiskEngine
locally or sends one request through ApiClient (HttpURLConnection). Settings
checks GET /api/health and GET /api/ready separately. A current database
does not imply that detection is available. The backend validates the POST
without opening a database session. It never processes a payment.

### Preliminary contract

POST /api/analyze accepts application/json up to 8192 bytes. The following
synthetic example uses integer paise. Only manual_payment and INR are supported.

```json
{
  "schema_version": "0.1",
  "client_request_id": "synthetic-request-001",
  "input_type": "manual_payment",
  "upi_id": "demo@example",
  "amount_minor_units": 15050,
  "currency": "INR",
  "note": "Refund verification",
  "intent": "receive",
  "context": {"source": "manual"},
  "language": "en",
  "client_version": "0.2.0"
}
```

The original form text goes through BigDecimal. The allowed range is 1 to
100000000 paise, matching the form ceiling of INR 1000000. The compatibility
adapter accepts an amount in rupees instead of amount_minor_units within
the versioned envelope. Use a decimal string with up to two fractional digits.
Both keys together are rejected. The unversioned client must upgrade.
Languages are en, te and hi. Client IDs are opaque correlation labels.
The server generates a separate UUID and returns it in X-Request-ID.

A validated request returns HTTP 501. Example response from local verification:

```json
{
  "schema_version": "0.1",
  "request_id": "f46f2962-5dd4-47e1-9699-7aa2bf11e93a",
  "status": "analysis_unavailable",
  "analysis_source": "backend",
  "risk_score": null,
  "confidence": null,
  "risk_level": "unknown",
  "reasons": [],
  "recommended_action": "insufficient_information",
  "message": "Request validated. Backend fraud detection is not yet available."
}
```

The app offers on-device rules explicitly on 501, timeout, malformed response,
unreachable server, rate limit or server failure. Invalid inputs must be corrected.
400, 413, 415 and 422 are input errors. 401 and 403 identify access problems.
503 on readiness distinguishes unavailable storage from incomplete migrations.
Retry is manual. No incomplete result enters history. The provisional 200 parser
requires a completed assessment, numeric score and confidence, risk level,
reasons, action and backend attribution. No backend currently produces one.

The client uses 5-second connect, 15-second read and 20-second UI deadlines.
Responses are bounded to 32768 bytes. Cancellation, navigation and Activity
stop invalidate pending callbacks. A timeout cannot retract a request already sent.

### Local setup from Windows PowerShell

Use Python 3.12, JDK 21, the Android SDK with platform and Build Tools 35,
and the checked-in Gradle wrapper. Set JAVA_HOME to a JDK 21 installation.
From the repository root, create backend\.venv if necessary with
`python -m venv backend\.venv`. Run the following in a dedicated shell.

```powershell
Set-Location 'C:\Users\tallu\TrustPay-Sentinel-AI\backend'
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
$env:DATABASE_URL = 'sqlite:///./trustpay.db'
& $py -m alembic upgrade head
& $py -m alembic current
& $py -m pytest -q
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second PowerShell window with one test device connected:

```powershell
Set-Location 'C:\Users\tallu\TrustPay-Sentinel-AI\android'
$env:ANDROID_HOME = "$HOME\AppData\Local\Android\Sdk"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
.\gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest --max-workers=2
& $adb devices
& $adb install -r app\build\outputs\apk\debug\app-debug.apk
& $adb shell am start -n com.trustpay.sentinel/.MainActivity
```

Open Settings via the profile icon. Enable backend mode, enter the origin,
save and choose Test connection. Load the fictional refund sample under Analyze.

- Emulator uses `http://10.0.2.2:8000`.
- USB uses `& $adb reverse tcp:8000 tcp:8000` and `http://127.0.0.1:8000`.
- For trusted private Wi-Fi, replace the Uvicorn host with the computer's
  private IPv4 address from ipconfig. Use that same IP in the app on port
  8000 and restrict firewall access to the test device. HTTP is unencrypted.
- Release builds ignore development preferences and reject HTTP. Configure
  the Gradle property trustpayHttpsUrl with an explicit HTTPS origin, no
  credentials, path or query. With no origin configured use local mode.
  TLS uses the platform trust store. Redirects are disabled.

### Instrumentation checks

Use a disposable emulator because these checks change demo preferences and
add synthetic local history. Install the test package after the debug app.
Run live with Uvicorn running, then stop Uvicorn with Ctrl+C before offline.

```powershell
& $adb install -r app\build\outputs\apk\androidTest\debug\app-debug-androidTest.apk
$runner = 'com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks'
& $adb shell am instrument -w -e mode live $runner
& $adb shell am instrument -w -e mode mock $runner
& $adb shell am instrument -w -e mode offline $runner
```

### Privacy and future persistence

Use synthetic information only. The note and fictional UPI identifier leave
the device in backend mode. Only a source category is sent for context.
Descriptions, claimed identities and file contents stay local. Pattern checks
can miss secrets and reject benign numbers. Never enter OTPs, PINs,
passwords, card or bank details, recordings or credentials. The device
stores completed demo history locally. There is no payment blocking,
authentication, external verification, scoring service or backend persistence
in this endpoint.

After authentication is introduced, resolve the owner from a verified principal,
open a transaction through get_db and call AnalysisRepository.create and
add_input with the server UUID and allowlisted metadata. Use ModelRepository
only for real executions. Never accept a client-selected owner. Until then,
persistence tests use isolated repository fixtures.

Hash columns do not establish audit integrity. Encryption at rest and regulatory compliance have not been verified.
