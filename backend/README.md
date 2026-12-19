# TrustPay Sentinel AI backend

## Phase 2 unified input processing

Open Analyze for manual payment or choose **QR, links, messages, files or voice**.
Use only synthetic examples. Configure Settings → backend mode before submitting.
Version 1.0 accepts all eleven types below. Version 0.1 remains manual only.
POST /api/analyze validates an 8192-byte JSON envelope, checks cancellation,
calls `app.processing.pipeline.process(envelope, analysis_reference)` and returns
501 analysis_unavailable. Prepared ModelInput stays in memory. No public
preview, media upload, payment execution or detection engine is enabled.

### Capture and review

- Manual UPI uses exact INR paise (1–100000000), a case-preserving address
  up to 100 characters, one @ and no internal whitespace. Unknown handles
  are unverified. Intent and action are independent. Review the masked
  identifier and declared context before sending.
- Android requests CAMERA only for scanning and RECORD_AUDIO only after
  voice consent. No SMS, contacts, storage or call permissions. Type, paste
  or explicitly share plain text. ZXing 3.5.3 decodes one QR. Inspect
  duplicate or conflicting URI parameters before continuing. Never follow
  extracted links. URLs are parsed locally without DNS or redirects.
- The system picker reads PNG/JPEG and PDF up to 10 MiB. Images are limited to
  40 megapixels and 12000 pixels per axis, then downsampled. ML Kit Latin
  16.0.1 runs on device. Correct text manually for Telugu and Hindi. Android
  PdfRenderer renders at most five pages for OCR, including text PDFs. No direct
  PDF text layer or signature verification. Encrypted or unreadable files
  require manual entry. The private PDF staging file is unlinked after opening.
  Long inputs require a shorter excerpt. OCR boxes remain local.
- SpeechRecognizer requests en-IN, te-IN or hi-IN. The installed provider
  may process audio remotely. Record only your own speech after consent,
  stop or cancel, then review and explicitly confirm. Type if unavailable.
  No audio is saved. Corrections identify the original method and discard
  machine confidence. Neither corrected text nor machine output proves identity.
- Reviewed text is capped at 500 characters. Credential filtering uses
  patterns and can miss contextual secrets or reject innocent codes.
  Do not enter real credentials, card numbers or account data. Anonymous
  API calls write no history. Explicit manual local rules retain the existing
  device history with a masked UPI address. No new offline scoring.

### Processing and evidence

The router produces NormalizedInput, ExtractedFeatureSet and EvidenceReference
inside ModelInput. The example below shows selected fields of a synthetic
refund request. The actual service generates UUIDs and UTC timestamps.

```json
{
  "normalized_fields": {"upi_id":"demo@example","amount_minor_units":150000,"currency":"INR","intent":"receive"},
  "source_metadata": {"source":"phone_call","requested_action":"send","payment_purpose":"refund"}
}
```

```json
{
  "extraction_status":"partial",
  "features":[{"feature_name":"intent","feature_value":"receive"},{"feature_name":"requested_action","feature_value":"send"}],
  "missing_features":["history","reputation"],
  "warnings":["CLAIMS_UNVERIFIED"]
}
```

`backend/app/processing/registry.py` exports REGISTRY and MODELS with types,
methods, sources, applicability, required and optional fields and dependencies.
Use `for_model(prepared, '3.7')` from the same pipeline module for a QR projection. Feature names link to evidence through source_reference. Lists are limited to
16 entries with a warning on overflow. Feature and missing-name limits are 128
to fit cross-model observations. Unknown is distinct from absent. Inspect
validation errors, missing names and applicability before consuming values.
Phrase spans are Unicode offsets in normalized text. Script hints cannot reliably
identify Romanized languages. Contextual regex matches can be wrong.
The optional internal history argument accepts up to 16 chronological events
from an authorized caller or synthetic fixture. Anonymous requests cannot supply it.

| Model | Prepared inputs | Remaining evidence |
|---|---|---|
| 3.1 Intent | Intent, action, verbs, purpose | Declarations as available |
| 3.2 Contradiction | Requested vs expected amounts and identities | Both sides needed |
| 3.3 Familiarity | Address, familiarity, counts, dates | Authorized history |
| 3.4 Amount | Paise, currency, sample values | Authorized baseline |
| 3.5 Message | Text, words, entities, phrase counts | Reviewed text |
| 3.6 Multilingual | NFC text, scripts, spans | Romanization uncertain |
| 3.7 QR | Scheme, fields, conflicts, warnings | Decodable payload |
| 3.8 URL | Host, port, lengths, IP and IDN flags | Public suffix and redirect data |
| 3.9 Identity | Sender, issuer, recipient, host | Trusted identity |
| 3.10 Behavior | Timestamps, gaps, sequence changes | Authorized events |
| 3.11 Reputation | Address, handle, evidence slots | Authorized reputation |
| 3.12 Receipt | Status, reference, conflicts and expectations | Verified settlement |
| 3.13 Purpose | Invoice fields, purpose, signature markers | Signed source and trusted keys |
| 3.14 Voice | Reviewed transcript, entities and language | Installed speech service for audio |

### Reproduce

Use the PowerShell environment, disposable SQLite database, Gradle builds and
ADB installation commands below. Additional checks from the repository root:

```powershell
Set-Location C:\Users\tallu\TrustPay-Sentinel-AI\backend
.\.venv\Scripts\python.exe -m pytest -q tests/test_processing.py
.\.venv\Scripts\python.exe -m pytest -q
Set-Location ..\android
.\gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest --max-workers=2
```

After installing both APKs, with the ADB variables defined below:

```powershell
& $adb -s $serial shell am instrument -w -e mode media $runner
```

The media group generates QR, receipt and PDF fixtures. For the camera group
use a disposable emulator with a back camera configured as imagefile and a
fully visible QR encoding `upi://pay?pa=demo@example`. Pre-grant CAMERA on
that emulator for automation only. The production UI asks at scan time.

```powershell
& $adb -s $serial shell pm grant com.trustpay.sentinel android.permission.CAMERA
& $adb -s $serial shell am instrument -w -e mode camera $runner
```

Live mode requires
ADB reverse and exercises manual plus ten other requests. The optional speech
probe requires API 33+ and a synthetic 16 kHz mono PCM16 file at
`/data/local/tmp/trustpay-synthetic.pcm` on a disposable AVD. It uses the
on-device recognizer. Inspect individual locale response codes even when the
probe completes. Error 12 means unsupported language and 13 means unavailable.


Phase 1, Task 1.4 adds versioned API contracts to the existing storage and readiness foundation. The FastAPI factory in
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

## Standard API contracts (Phase 1, Task 1.4)

**Available today.** POST /api/analyze prepares model input for all 11 version 1.0 types in memory. Both versions return HTTP 501 for valid
requests because backend detection is unavailable. GET /api/health and
GET /api/ready check liveness and database readiness independently.
The Android Analyze screen uses 1.0. The optional on-device rules run separately
and keep their own label, scores and history. No fusion occurs.

### Version policy

- API schema 0.1 retains the flat manual request, legacy rupee adapter and
  flat 501 response with null risk and confidence. The adapter requires exactly
  one amount representation. Use an exact rupee decimal string with at most
  two decimal places if amount_minor_units is absent. The old serializer
  AnalysisRequest.json() remains available. Parsed v0.1 field errors retain
  detail and request_id. Transport failures before version detection use 1.0
  errors. Unsupported versions are rejected without inference or retries.
- API schema 1.0 separates metadata from payload. It supports integer INR paise
  only, from 1 through 100000000. No legacy amount alias is allowed. The client
  version 0.2.0 identifies the app independently of the schema. captured_at
  is an offset-aware capture time, optional for older sources. Missing times
  stay absent or null. The adapter preserves source and intent and never
  converts scores. Client and server IDs have distinct roles. Android checks
  the echoed client ID before using a response.
- Introduce incompatible fields through a new explicit version and adapter.
  Run both fixture suites and coordinate client rollout before retiring a
  version. Strict consumers reject unknown fields, even optional additions.

### Wire examples

Synthetic 1.0 manual payment, from backend/contracts/examples/request.json:

```json
{
  "schema_version": "1.0",
  "client_request_id": "synthetic-request-001",
  "input_type": "manual_payment",
  "input_source": "manual",
  "language": "en",
  "client_version": "0.2.0",
  "captured_at": "2026-01-01T00:00:00Z",
  "payload": {
    "upi_id": "demo@example",
    "amount_minor_units": 15050,
    "currency": "INR",
    "note": "Refund verification",
    "intent": "receive"
  },
  "context": {
    "source": "manual"
  }
}
```

A 1.0 response carries schema_version, request_id, client_request_id, status,
analysis_source, assessment, model_outputs, interventions, warnings, message
and processing_time_ms. The elapsed value measures request reading and validation
using a monotonic clock in whole milliseconds. Zero is possible. The current
response always has status analysis_unavailable, source backend, a null
assessment, empty outputs and interventions and warning MODEL_UNAVAILABLE.
See backend/contracts/examples/unavailable.json for a fixture.

A 1.0 error contains schema_version, request_id, error_code, message, field_errors
and retryable. The field list uses only predefined names and issue codes.
HTTP 400 covers malformed or duplicate JSON, 413 the 8192-byte body limit,
415 the media type and 422 invalid fields, unsupported input or version.
Android uses local error text and never renders raw server failures.
The client accepts at most 32768 response bytes, uses 5-second connection
and 18-second read timeouts with a 20-second UI deadline, and does not
automatically retry POST requests. Invalid entries must be corrected. Timeout,
unavailability and network errors allow explicit local analysis. Cancellation,
navigation and repeated taps cannot commit an incomplete response to history.

### Pipeline inventory

Python definitions live in backend/app/contracts. See backend/contracts/schemas
for the generated field types and bounds, and backend/contracts/examples for
positive and negative examples. The request input_type selects the payload.
Context source and input_source must agree. Source and language must also
match any corresponding payload fields. All rows are supported by 1.0.

| Input | Contract fields |
| --- | --- |
| manual_payment | Fictional UPI ID, integer paise, INR, optional note and intent |
| upi_id | Identifier and optional declared name |
| upi_link | UPI link text and source channel |
| qr_code | Previously decoded content, optional format and evidence ID |
| sms | Sanitized text, optional masked sender, SMS source and language |
| scam_message | Sanitized text, optional masked sender, source and language |
| screenshot | Extracted text, evidence ID and optional extraction metadata |
| invoice | Sanitized description and optional invoice and merchant references, paise, INR and evidence ID |
| payment_receipt | Reviewed text or structured receipt fields, evidence ID and unverified or user-reported provenance |
| voice_transcript | Sanitized text, language, required consent ID and optional confidence |
| url | HTTP or HTTPS text and channel, never fetched |

Stages 1–3 prepare inputs. Later stages are data definitions only.

1. NormalizedInput records normalization version, source, input ID and time.
   Missing and invalid states have null fields. Invalid and partial states
   carry errors. Android performs media extraction before submission.
2. ExtractedFeatureSet retains the input ID, version, extraction status, warnings
   and missing names. Each feature records its method, version, source, time
   and optional confidence. Values can be Boolean, signed 64-bit integer,
   finite decimal, text or a labeled list of up to 16 scalars. Missing values
   never become zero or false.
3. EvidenceReference separates user-provided, local, model, authorized external
   and synthetic origins. Only authorized external provenance permits the
   externally_verified label. This constraint cannot verify an external claim.
   ModelInput binds source, features and normalized input to one reference and
   includes policy, capture, version and consent metadata. Supply authorized evidence only.
   Call check_evidence on any returned references before later persistence.
4. ModelOutput separates the score (integer 0–100), confidence (0–1), risk
   label and sufficiency. Failed, skipped or insufficient results have null
   scores and confidence with unknown risk. Failures require an error code.
   backend/contracts/reasons.json maps reserved codes to localization keys for
   en, te and hi. No translations or detection capabilities are implied.
5. RiskAssessment records positive revision numbers, the engine version,
   outputs, missing model IDs, reason codes, explanation, action and timestamp.
   Partial results require a completed model and an explicit gap. Unavailable
   results cannot claim a score or safety. No thresholds or fusion are defined.
6. InterventionRecommendation records warning type, status, questions,
   evidence IDs, action and confirmation flag. It cannot block or execute
   a payment. Android displays only validated completed backend results.
   Synthetic scored examples are fixtures for tests only.

### Database mapping and boundaries

Input types, execution status, risk level, action and intervention values
follow the existing constraints. Map language en/te/hi to English/Telugu/Hindi.
Map integer and decimal features to numeric, string to categorical and keep
boolean and structured unchanged. Analysis partial and analysis_unavailable
are wire states with no direct database session status. Never persist them as
completed sessions. Map recommendation_status to intervention_status only
after an intervention exists. Model indicators are not uploaded evidence.
The current route never accepts owner IDs or opens a database session.
No migration or change to the older JSON storage allowlists is included.
Authentication, verified ownership, authorization and persistence remain future
work. Do not write full envelopes into the existing normalized metadata column.

### Contract generation and cross-platform checks

Use Python 3.12, JDK 21 and SDK 35. From the repository root in PowerShell:

```powershell
Set-Location 'C:\Users\tallu\TrustPay-Sentinel-AI'
$env:ANDROID_HOME = "$HOME\AppData\Local\Android\Sdk"
Set-Location backend
.\.venv\Scripts\python.exe -m app.contracts.generate
Set-Location ..\android
.\gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest --max-workers=2
Set-Location ..\backend
.\.venv\Scripts\python.exe -m pytest -q
```

The generator uses the pinned Pydantic 2.14.4 and writes the individual schemas, localization keys, a fixed Python
request from legacy.json and the Android resource trustpay-contracts.json.
The JVM tests consume shared JSON from the repository and emit a synthetic
request under android/app/build/contracts. Python validates the saved Java
snapshot and the local JVM output when present. Run Gradle first to exercise
both directions. A drift test compares regenerated content with saved files.
JSON Schema describes structure. Run the validators too for discriminator
matching, state consistency, provenance, sensitive text and duplicate keys.
The Android Wire reader implements only the emitted wire subset. Review it
when changing schema keywords. Swagger documents both request versions.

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
# The default live origin is http://10.0.2.2:8000.
# Use this explicit reverse tunnel when the emulator lacks a host network route.
& $adb reverse tcp:8000 tcp:8000
& $adb shell am instrument -w -e mode live -e origin http://127.0.0.1:8000 $runner
& $adb reverse --remove tcp:8000
& $adb shell am instrument -w -e mode mock $runner
# Stop Uvicorn in the server shell before the offline group.
& $adb shell am instrument -w -e mode offline $runner
```

### Privacy and future persistence

Use synthetic information only. Backend mode sends reviewed text, the supplied
payment fields, claims, source and context to your configured server. Images,
PDF bytes and audio are excluded from the JSON request. Pattern checks
can miss secrets and reject benign numbers. Never enter OTPs, PINs,
passwords, card or bank details, recordings or credentials. The device
stores completed demo history locally. There is no payment blocking,
authentication, external verification, scoring service or backend persistence
in this endpoint.

After authentication is introduced, resolve the owner from a verified principal,
open a function-scoped transaction through get_db and use SessionManager for lifecycle changes.
Limit add_input to the server UUID and allowlisted metadata. Use ModelRepository
only for real executions. Never accept a client-selected owner. Until then,
persistence tests use isolated repository fixtures.

Hash columns do not establish audit integrity. Encryption at rest and regulatory compliance have not been verified.

## Phase 1 Task 1.5 execution and recovery

### Request lifecycle

```text
HTTP -> RequestContext -> validating -> processing -> analysis_unavailable (501)
                           |             |
                           +-> failed    +-> completed / partial / failed
Active states -> cancelled or expired
```

Valid public submissions prepare features before reporting unavailability.
Completion and partial results are reserved for future processing. The following
mapping describes compatibility, without enabling extra public endpoints.

| Execution state | Allowed next states | Database status | Public status |
|---|---|---|---|
| created | validating, cancelled, expired | pending | pending |
| validating | processing, failed, cancelled, expired | pending | pending |
| processing | completed, partial, failed, cancelled, expired, analysis_unavailable | processing | processing |
| completed | none | completed | completed |
| partial | none | completed | partial |
| failed | none | failed | failed |
| cancelled | none | cancelled | cancelled |
| expired | none | failed | failed |
| analysis_unavailable | none | failed | analysis_unavailable |

RequestContext generates a server UUID per request, sets X-Request-ID and
propagates it through request state, a scoped ContextVar, application logs and
analysis/error bodies. Client identifiers are separate and never confer ownership.
ExecutionContext holds session and request IDs, validated type and version,
UTC timestamps, attempt and parent, state and safe failure code. A reentrant
lock protects transitions. ANALYSIS_EXECUTION_TIMEOUT_SECONDS defaults to 15
and must be positive and at most 16. Live checkpoints measure monotonic time.
An async cancellation scope bounds waits. Deadlines and cancellation prevent late
publication. Disconnect detection is best effort. Repeated cancellation is a
no-op. Blocking code must cooperate at checkpoints. There is no public cancel API.

### Internal persistence

Anonymous POST /api/analyze uses memory only. No anonymous history, durable
replay guarantee, authentication, payment storage or backend scoring is provided.
Only internal callers with a trusted owner and validated input may use
SessionManager. TrustedOwner is an internal assertion by the caller. Never derive
it from a client ID, header or body. Configure a dedicated random
ANALYSIS_IDEMPOTENCY_KEY (at least 32 bytes, kept outside source control)
before using internal creation. A keyed SHA-256 digest covers owner, wire
version and canonical input. A unique owner/client ID/attempt index arbitrates
concurrent inserts. Identical submissions return the existing attempt, conflicting
reuse returns 409. Explicit retries of failed, expired, cancelled or unavailable
work reference the parent and increment the attempt. Keep the key stable for replays.

Alembic 0002_execution adds nullable lifecycle, request digest, client ID,
version, attempt, parent, expiry, processing start and failure fields plus
uniqueness and expiry indexes to analysis_sessions. All 16 tables remain.
Legacy rows retain coarse statuses and cannot update managed sessions through
the compatibility method. started_at retains creation semantics for storage.
processing_at records actual processing. Downgrade removes execution metadata.

Use a short transaction(engine) unit per operation. Repositories flush and
the outer scope commits, rolls back on failure and closes the session. For
HTTP writes use Depends(get_db, scope="function") so commit precedes response
publication. SQLite reserves the writer and PostgreSQL uses a row lock.
Owner and expected state constrain the update. Check the returned state because
a late transition becomes expired. Persisted checks use UTC across restarts.
overdue() finds up to 100 candidates per owner. No background worker runs.
PostgreSQL locking still needs runtime verification.

### Public errors

TrustPayException groups validation, resource and ownership, session,
dependency, analysis availability and internal errors. FastAPI handlers and
the outer HTTP boundary normalize exceptions before response start. After
headers are sent a stream cannot be replaced. Safe Allow and Retry-After
headers survive. Logs use route templates, timing, method, status, state,
component and safe codes. Keep access logs disabled to avoid query strings.
Never log payloads, credentials, raw exceptions or client identifiers.

Version 1.0 errors carry schema_version, request_id, error_code, message,
field_errors and retryable. Recognized 0.1 errors retain detail and request_id.
Unparseable requests default to the standard envelope. Valid requests still
receive the version-specific 501 analysis response without predictions.
The Task 1.4 wire names UNSUPPORTED_INPUT, UNSUPPORTED_VERSION and
UNSUPPORTED_MEDIA represent unsupported input type, schema version and media
type respectively. 401 and 429 are reserved. Dependency mappings do not
imply any active external integrations.

| Code | HTTP | Manual retry eligible |
|---|---|---|
| INVALID_INPUT | 422 | no |
| INVALID_AMOUNT | 422 | no |
| INVALID_UPI_ID | 422 | no |
| UNSUPPORTED_INPUT | 422 | no |
| UNSUPPORTED_VERSION | 422 | no |
| INVALID_REQUEST_ID | 422 | no |
| RESOURCE_NOT_FOUND | 404 | no |
| ACCESS_DENIED | 403 | no |
| INVALID_SESSION_TRANSITION | 409 | no |
| DUPLICATE_REQUEST | 409 | no |
| REQUEST_TOO_LARGE | 413 | no |
| UNSUPPORTED_MEDIA | 415 | no |
| VALIDATION_FAILED | 422 | no |
| DATABASE_UNAVAILABLE | 503 | yes |
| DATABASE_TRANSACTION_FAILED | 500 | no |
| EXECUTION_TIMEOUT | 504 | yes |
| EXECUTION_CANCELLED | 409 | no |
| ANALYSIS_UNAVAILABLE | 501 | no |
| EXTERNAL_SERVICE_UNAVAILABLE | 503 | yes |
| INVALID_DEPENDENCY_RESPONSE | 502 | yes |
| INTERNAL_ERROR | 500 | no |
| INVALID_JSON | 400 | no |
| INVALID_REQUEST | 400 | no |
| AUTHENTICATION_REQUIRED | 401 | no |
| METHOD_NOT_ALLOWED | 405 | no |
| REQUEST_LIMIT_EXCEEDED | 429 | yes |

### Android recovery

ApiErrorMapper checks the code, status, retry flag and UUID correlation.
The UI displays local text and a validated diagnostic reference. Correct invalid
fields before submitting again. Network failures and timeouts preserve inputs
and allow manual retry or explicitly selected local rules. A 501 offers local
rules with accurate source labeling. Malformed responses cannot create a
backend assessment. No automatic POST retries occur. Cancel restores controls,
disconnects the client and invalidates stale callbacks without writing completed
history. The server may already have finished. Connection, read and UI limits
are 5, 18 and 20 seconds. Release HTTPS protections remain in effect.

### Reproduce on Windows

In PowerShell with Python 3.12, run the following from a fresh shell.
Use a new disposable SQLite file for each run. Stop Uvicorn with Ctrl+C.

```powershell
Set-Location C:\Users\tallu\TrustPay-Sentinel-AI\backend
if (!(Test-Path .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py -m pip check
$env:DATABASE_URL = "sqlite:///$env:TEMP/trustpay-$([guid]::NewGuid()).db"
& $py -m pytest -q
& $py -m alembic upgrade head
& $py -m alembic current
& $py -m alembic check
& $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another PowerShell window use JDK 21 and SDK 35. Adjust JAVA_HOME for
your installation. Start a disposable API 35 AVD in Android Studio and use
its serial from adb devices. Use synthetic input only. Check for PASS for each
mode. Remove the tunnel before offline testing so emulator loopback is closed.

```powershell
Set-Location C:\Users\tallu\TrustPay-Sentinel-AI\android
$env:JAVA_HOME = (Get-ChildItem "$env:TEMP\trustpay-jdk21" -Directory | Select-Object -First 1).FullName
$env:ANDROID_HOME = "$HOME\AppData\Local\Android\Sdk"
.\gradlew.bat testDebugUnitTest --max-workers=2
.\gradlew.bat assembleDebug --max-workers=2
.\gradlew.bat assembleDebugAndroidTest --max-workers=2
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
& $adb devices
$serial = 'emulator-5580'
& $adb -s $serial install -r app/build/outputs/apk/debug/app-debug.apk
& $adb -s $serial install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
$runner = 'com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks'
& $adb -s $serial reverse tcp:8000 tcp:8000
& $adb -s $serial shell am instrument -w -e mode live -e origin http://127.0.0.1:8000 $runner
& $adb -s $serial reverse --remove tcp:8000
foreach ($mode in 'offline','mock','timeout') {
    & $adb -s $serial shell am instrument -w -e mode $mode -e origin http://127.0.0.1:8000 $runner
}
```

Physical devices and production services require separate verification.
