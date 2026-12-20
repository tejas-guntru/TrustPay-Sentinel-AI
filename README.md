# TrustPay Sentinel AI — UPI Fraud Analysis and Scam Journey Investigation

**Android Java** · `Python 3.12` · `FastAPI 0.121.3` · `scikit-learn 1.6.1` · **6 interface languages**

**HackWithAditya 2026 · Phase 2 · HWA26-XDS4**

A caller promises a refund, asks for a small verification payment, then sends a larger collect request. Each step may look plausible on its own. TrustPay Sentinel AI connects the requests, explains why the payment direction conflicts with the promise, and lets the user preserve evidence before deciding what to do.

The native Android client supports local rule checks and a protected FastAPI investigation workspace. The prototype uses fictional transactions. It cannot transfer funds, confirm bank settlement, block an account or submit a complaint.

[Run the models](#model-execution) · [Architecture](#system-architecture) · [Features](#key-features) · [Quick start](#quick-start) · [Docker](#docker-compose) · [Configuration](#environment-variables) · [Walkthrough](#operation-guide) · [Tests](#testing-and-validation) · [Results](#measured-results)

---

## System Architecture

### Proposed system design

The diagram maps the supplied system design to a future distributed deployment. The local prototype runs with Android, one FastAPI service and SQLite.

```mermaid
flowchart TB
    U["Web and mobile clients"] --> DNS["DNS"] --> LB["Nginx load balancer"]
    CDN["CDN · static assets"] --> U
    LB --> G1["FastAPI gateway 1"]
    LB --> G2["FastAPI gateway 2"]
    G1 --> AUTH["JWT · role checks · rate limits"]
    G2 --> AUTH
    AUTH --> ORCH["Request and case orchestration"]
    AUTH --> MEDIA["Evidence and media service"]
    REF["Synthetic sources and reports"] --> SEARCH["Search and reference checks"]
    SEARCH --> ORCH
    ORCH <--> CACHE[("Redis cache")]
    ORCH --> AI["ML and graph analysis"]
    AI --> CASES[("Users · requests · cases")]
    ORCH --> CASES
    MEDIA --> STORE[("File and object storage")]
    STORE --> Q["Media processing queue"] --> WORK["Media workers"]
    WORK --> CASES
    AI --> ALERT["Notification queue"] --> FEED["In-app alerts"]
    CASES --> DW[("Analytics warehouse")] --> REPORT["Reports and dashboards"]
    classDef entry fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef engine fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    classDef storage fill:#fef3c7,stroke:#b45309,color:#78350f
    class U,DNS,LB,G1,G2,CDN entry
    class AI,AUTH,ORCH,MEDIA,SEARCH engine
    class CACHE,CASES,STORE,DW storage
```

### Implemented data flow

```mermaid
flowchart TD
    A[Android payment review] --> B{Analysis mode}
    B -->|On device| C[Local rule checks]
    C --> D[Risk explanation and next steps]
    B -->|Protected workspace| E[FastAPI authentication and role checks]
    E --> F[Validate and normalize input]
    F --> G[Extract payment and message features]
    G --> H[Applicable detection engines]
    H --> I[Combine signals and explain uncertainty]
    I --> D
    I --> J[Correlate events within the incident]
    J --> K[(SQLite case and evidence records)]
    K --> L[Verify evidence integrity]
    L --> M[PDF report and complaint draft]
```

### Protected investigation sequence

```mermaid
sequenceDiagram
    actor Owner
    participant App as Android
    participant API as FastAPI
    participant ML as Detection engines
    participant DB as Case storage
    Owner->>App: Review a payment request
    App->>API: Submit input with session token
    API->>API: Check identity, ownership and input
    API->>ML: Analyze available context
    ML-->>API: Signals and missing evidence
    API->>DB: Store encrypted event
    DB-->>API: Incident timeline
    API-->>App: Risk level, reasons and next step
    opt Owner requests a report
        App->>API: Request incident report
        API->>DB: Retrieve authorized evidence
        alt Integrity checks pass
            API-->>App: PDF and complaint draft
        else Evidence mismatch
            API-->>App: Reject report generation
        end
    end
```

### Subsystem data flows

1. **Payment analysis** compares the declared purpose, requested action, recipient, amount and available context. A promised credit followed by a debit request is a reason to pause.
2. **Journey detection** links events within an incident using shared references, device or thread identifiers and phrase similarity. The correlation window is one hour. Similar wording alone cannot establish escalation.
3. **Evidence and reporting** stores encrypted records, verifies their hashes and builds a timeline. The owner can preview a PDF and copy a complaint draft for review.
4. **Access control** checks the authenticated account, role, ownership and analyst assignment before releasing case data. Administrators manage access and audit information.
5. **Accessibility** provides a language switch, four-step onboarding, simple mode, text scaling and spoken safety guidance when the selected voice is available.

### Concurrency and storage

The development backend reuses initialized models. A per-process lock serializes SQLite writes on protected lab POST routes to avoid transaction conflicts. The local profile uses one Uvicorn worker. PostgreSQL configuration is available through SQLAlchemy and Psycopg. Multi-worker behavior and PostgreSQL performance require separate testing.

## Key Features

| Requirement | What to evaluate | Implementation |
|---|---|---|
| R1 · Payment request analysis | Compare a familiar payment with a refund that requires a debit. Inspect explanations and missing evidence. | [Detection engines](backend/app/detection_models/runner.py) |
| R2 · Scam journey detection | Follow a sequence of increasing demands and inspect the linked warnings. | [Journey service](backend/app/services/journey.py) |
| R3 · Evidence and reporting | Verify an original and an altered copy, inspect the timeline and preview a PDF. | [Protected routes](backend/app/api/routes/lab.py) |
| R4 · Access and security | Compare owner, other user, administrator and assigned analyst permissions. | [Authentication](backend/app/security/demo.py) |
| R5 · Multilingual accessibility | Switch languages during a review, preserve entered values and replay the guide. | [Language manager](android/app/src/main/java/com/trustpay/sentinel/LocaleManager.java) |
| NFR · Reliability and performance | Measure latency, concurrent requests and behavior when the server is unavailable. | [NFR tests](backend/tests/test_nfr.py) |

### Detection coverage

| Group | Checks |
|---|---|
| Payment context | Intent, contradiction, recipient familiarity and amount anomaly |
| Messages and links | Scam messages, multilingual text, QR content and URL structure |
| Identity and activity | Merchant identity, behavioral anomalies and recipient reputation |
| Supporting evidence | Payment receipts, proof of purpose and voice transcripts |
| Supplementary engines | Hybrid risk, fraud classification, graph patterns, clustering, account anomalies and analysis history |

These 14 primary and six supplementary engines run where applicable. Journey correlation is evaluated separately as the 21st feature. Missing history or independent confirmation can produce an unknown result. A valid QR format, familiar recipient or consistent receipt cannot establish that a payment is safe.

**Interface languages** include English, తెలుగు, हिन्दी, தமிழ், ಕನ್ನಡ and मराठी. The backend analysis contract accepts English, Telugu and Hindi. Tamil, Kannada and Marathi are interface options only. Transcript analysis operates on supplied text. The app does not monitor live calls.

## Technical Stack

| Layer | Technology |
|---|---|
| Android | Native Java, Android SDK 35, Gradle wrapper, Android Keystore, TextToSpeech |
| API | Python 3.12, FastAPI, Uvicorn, Pydantic Settings |
| Analysis | scikit-learn, NumPy, SciPy, NetworkX, contextual rules |
| Persistence | SQLAlchemy, Alembic, SQLite, optional PostgreSQL driver |
| Security and reporting | Argon2id, JWT, AES-GCM, SHA-256, ReportLab |
| Testing and packaging | Pytest, HTTPX, Android JVM tests, instrumentation, Docker Compose configuration |

## Project Structure

```text
.
├── android/
│   └── app/src/
│       ├── main/                   Android client and localized resources
│       ├── test/                   JVM tests
│       └── androidTest/            Emulator and device checks
├── backend/
│   ├── app/
│   │   ├── api/                    Routes
│   │   ├── processing/             Normalization and feature extraction
│   │   ├── detection_models/       Detection and risk scoring
│   │   ├── database/               Persistence
│   │   ├── security/               Authentication and authorization
│   │   └── services/               Journey and evidence handling
│   ├── alembic/                    Schema migrations
│   ├── tests/                      Fixtures, regression tests and evaluation
│   ├── demo.ps1                    Disposable local workspace
│   ├── requirements.txt            Pinned Python dependencies
│   └── Dockerfile
├── docker-compose.yml
├── VALIDATION_RESULTS.json         Per-scenario outcomes
└── R5_NFR_RESULTS.md               Evaluation methodology and scorecards
```

## Installation & Prerequisites

Choose one route for the review. Only one server can use port 8000 at a time.

| Goal | Start here | Required software |
|---|---|---|
| Run nine synthetic examples without a device or server | [Model execution](#model-execution) | Python 3.12 |
| Review the protected Android workflow | [Quick start](#quick-start) | Python 3.12, PowerShell, Android toolchain |
| Inspect the backend service and database readiness | [Docker Compose](#docker-compose) | Docker Engine, Compose plugin, Python for key generation |
| Inspect the API without Docker | [Direct Python server](#direct-python-server) | Python 3.12 |

The client is native Android. No Node.js, React or Vite installation is needed. Use Python 3.12 for the backend because the SQLite connection configuration uses its transaction-control API.

### Get the source

If you already extracted the submission archive, open its root directory. Otherwise clone the [project repository](https://github.com/tejas-guntru/TrustPay-Sentinel-AI).

```bash
git clone --branch main https://github.com/tejas-guntru/TrustPay-Sentinel-AI.git
cd TrustPay-Sentinel-AI
git rev-parse HEAD
git status --short
```

Record the commit used for evaluation. The final validation commands require the evaluation files listed below. If they are absent from your revision, use the complete submission checkout.

```powershell
$required = @(
    "backend/requirements.txt", "backend/app/main.py", "backend/demo.ps1",
    "backend/Dockerfile", "docker-compose.yml", "android/gradlew.bat",
    "backend/tests/run_validation.py", "backend/tests/fixtures/validation_cases.json"
)
$required | Where-Object { -not (Test-Path -LiteralPath $_) }
```

An empty result means all listed paths exist.

### Android build requirements

Use Windows PowerShell with Python 3.12, JDK 21, Android SDK Platform 35 and Android SDK Platform-Tools. Start one emulator or connect one authorized USB debugging device running Android 7.0 or later. The tested emulator used API 35. Internet access is needed for the initial dependency downloads.

## Quick Start

### 1. Open the project and install dependencies

Extract the submitted code archive or open the repository checkout. Start PowerShell in the directory containing both `backend` and `android`.

```powershell
py -3.12 -m venv backend\.venv
$py = ".\backend\.venv\Scripts\python.exe"
& $py -m pip install -r backend\requirements.txt
& $py -m pip check
```

For Linux or macOS, the equivalent Python setup from the repository root is below. The Windows launch script is specific to PowerShell.

```bash
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python -m pip check
```

### 2. Start the protected backend

```powershell
.\backend\demo.ps1
```

Keep this terminal open and private. The script creates a fresh temporary SQLite database, applies migrations, generates independent keys, creates disposable accounts and starts Uvicorn on `127.0.0.1:8000`. Use the generated credentials displayed in that terminal. Restarting the script creates a new workspace.

### 3. Verify the service

Open a second PowerShell terminal at the repository root.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/ready
```

The first endpoint should return `healthy`. The second checks the database connection and migration state. Explore the running API in [Swagger UI](http://127.0.0.1:8000/docs).

### 4. Build, install and connect Android

**Android Studio** — Open the `android/` directory containing `settings.gradle`. Allow Gradle sync to finish, choose the **app** debug configuration, select a device and press **Run**. For the protected workspace, also run the ADB reverse command below.

**PowerShell** — Set `JAVA_HOME` to your JDK 21 installation. Adjust the SDK path if your installation uses another location.

```powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
& $adb devices
Push-Location android
.\gradlew.bat :app:assembleDebug
Pop-Location
& $adb install -r .\android\app\build\outputs\apk\debug\app-debug.apk
& $adb reverse tcp:8000 tcp:8000
```

The debug APK is written to `android/app/build/outputs/apk/debug/app-debug.apk`. On Linux or macOS, build with `cd android && sh gradlew :app:assembleDebug` from the project root.

Confirm that exactly one device is listed as `device`. The protected workspace uses `127.0.0.1:8000` through ADB reverse. For the configurable standard emulator client, the Android emulator host address is `http://10.0.2.2:8000`.

Open **TrustPay Sentinel AI → Protected demo workspace**. Sign in using the generated owner account. Use the ordinary on-device mode for local rule checks without the server.

### 5. Shut down

Stop Uvicorn with **Ctrl+C** in the first terminal. Remove the forwarding rule in the second terminal.

```powershell
& $adb reverse --remove tcp:8000
```

## Environment Variables

The quick-start script sets the values required for the local protected workflow. For manual configuration, consult [backend/.env.example](backend/.env.example). Keep local secrets out of source control and screenshots.

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | Defaults to `production`. The protected development workspace requires `development`. |
| `DATABASE_URL` | SQLAlchemy connection string. The quick start creates a temporary SQLite database. |
| `PROTOTYPE_ASSESSMENT` | Enables the prototype assessment path in the local script. |
| `TRUSTPAY_LAB` | Set to `1` only for the protected development workspace. |
| `LAB_SIGN`, `LAB_SEAL` | Separate random 32-byte keys encoded as hexadecimal for JWT signing and record encryption. |
| `RECIPIENT_HMAC_KEY` | Secret used to derive recipient references. Keep stable for persistent data. |
| `ANALYSIS_IDEMPOTENCY_KEY` | Independent secret for request deduplication. Required by Compose. |
| `CORS_ORIGINS` | JSON list of explicitly allowed origins. Defaults to an empty list. |
| `LOG_LEVEL`, `DATABASE_ECHO` | Logging controls. Keep database echo disabled. |
| `LOGIN_PER_MINUTE`, `ANALYSIS_PER_MINUTE`, `LAB_PER_MINUTE` | Per-process request limits. Defaults are 12, 90 and 120. |

## Docker Compose

The [Compose configuration](docker-compose.yml) builds the [Python 3.12 backend image](backend/Dockerfile), runs Alembic migrations and starts Uvicorn as a non-root user. The host binding is `127.0.0.1:8000`. SQLite data lives in a named volume. Docker runtime verification is pending.

For a fresh disposable run, choose **one** key generation block. If reopening an existing database, supply its original keys from your private secret store. Generating new keys on every restart can break continuity. Keep keys out of Git, screenshots and logs.

**Windows PowerShell**

```powershell
$env:RECIPIENT_HMAC_KEY = py -3.12 -c "import secrets; print(secrets.token_hex(32))"
$env:ANALYSIS_IDEMPOTENCY_KEY = py -3.12 -c "import secrets; print(secrets.token_hex(32))"
```

**Linux or macOS**

```bash
export RECIPIENT_HMAC_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export ANALYSIS_IDEMPOTENCY_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```

**Start and inspect** — Run in the same terminal at the repository root.

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=50 backend
```

Check [health](http://127.0.0.1:8000/api/health), [database readiness](http://127.0.0.1:8000/api/ready) and [interactive API documentation](http://127.0.0.1:8000/docs). A healthy process can still have an outdated schema. Check the migration log if readiness returns HTTP 503.

Stop with `docker compose down` to retain the named volume. The default profile leaves development login disabled. For the protected Android walkthrough, stop Compose and use the [PowerShell quick start](#quick-start).

## Direct Python server

After installing dependencies, use one of these blocks from the project root for a local API inspection. They use the ordinary service settings. Use a separate test database if you have an existing environment configured.

**Windows PowerShell**

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "Database migration failed" }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

**Linux or macOS**

```bash
cd backend
.venv/bin/python -m alembic upgrade head &&
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open `/docs` to see the routes enabled by the current configuration. Stop with **Ctrl+C**. Return to the repository root with `cd ..`.

## Model Execution

### Run the built-in examples

After [installing the Python dependencies](#quick-start), run the following from the repository root. No Android device, Docker service, external model download or separate inference server is required.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -X utf8 -m app.detection_models.demo
Pop-Location
```

On Linux or macOS, use `(cd backend && .venv/bin/python -X utf8 -m app.detection_models.demo)`.

The [example runner](backend/app/detection_models/demo.py) prepares synthetic inputs, initializes the models and calls the relevant engine for each case. Each line includes the case, engine, classification, score, evidence sufficiency, reason codes and elapsed milliseconds.

| Example | Observed output | Component score |
|---|---|---:|
| Weekly transfer | `FAMILIAR` | 10 |
| Twenty-fold increase | `UNFAMILIAR_PATTERN` | 80 |
| Unexpected collect | `UNFAMILIAR_PATTERN` | 80 |
| Refund message | `SCAM` | 80 |
| Swapped QR | `QR_REVIEW` | 75 |
| Receipt amount mismatch | `RECEIPT_INCONSISTENT` | 75 |
| Personal collector | `COLLECTOR` | 73 |
| Merchant hub | `MERCHANT_HUB` | 15 |
| Cold start | `insufficient_evidence` | No score |

Compare the weekly transfer and the twenty-fold increase. The recipient remains familiar, but the amount departs from the prior pattern. Compare the two hubs to see how merchant context changes the interpretation of a high-volume account. The cold-start case has no usable history and produces no familiarity score.

### How the pipeline works

| Stage | Method and purpose |
|---|---|
| Normalize | Contract validation and pattern matching parse reviewed text, amounts, UPI identifiers and QR fields. |
| Interpret | TF-IDF features and logistic regression classify text and intent. Rules compare the stated purpose with the requested money movement. |
| Compare | Historical medians, median absolute deviation and isolation forests flag unusual amounts and behavior where sufficient history exists. |
| Link | Shared identifiers and cosine similarity help connect observations. NetworkX breadth-first traversal and connected components organize the incident timeline. |
| Assess | The contextual scorer combines available evidence, a learned estimate and explicit rules. Grouping limits repeated contributions from related signals. |
| Verify | SHA-256 checks stored evidence integrity. Ed25519 verifies signed synthetic invoices against the development issuer. Neither establishes settlement. |

The [training module](backend/app/detection_models/training.py) fits and caches the prototype estimators in memory. [metrics.json](metrics.json) contains earlier evaluation summaries. [acceptance.json](acceptance.json) preserves the historical workbook outcomes. Neither file is loaded as model weights. The separate final benchmark uses the frozen validation fixtures.

### Interpret a combined score

The [contextual scorer](backend/app/detection_models/context_score.py) assigns the following relative weights to available signal groups.

| Intent | Social cues | Relationship | Identity | Behavior | Channel | Network |
|---:|---:|---:|---:|---:|---:|---:|
| 25 | 20 | 15 | 15 | 10 | 10 | 5 |

The scorer normalizes over available groups. Its initial blend uses 75% of the weighted group score and 25% of the learned estimate when available. Evidence limits and explicit rules can change the result. Missing meaningful evidence yields an unknown result.

| Combined index | Band |
|---|---|
| 0–25 | Low |
| 26–50 | Medium |
| 51–75 | High |
| 76–100 | Critical |

These bands apply to the combined prototype index. Individual engines have their own outputs. A score of 80 does not mean an 80% probability of fraud.

## Operation Guide

| Step | Action | What to look for |
|---|---|---|
| 1 | Sign in as the generated `alice` account. Choose **Weekly friend payment**. | Inspect the score, reasons and available history. |
| 2 | Return to the dashboard and select **Start refund journey**. Add the ₹10, ₹2,000 and ₹5,000 events in order. | Review the change in payment direction, linked events and intervention advice. |
| 3 | Open **Evidence vault** and select **Verify and test altered copy**. | The original should match and the altered copy should fail verification. |
| 4 | Open **Incident reports → Generate PDF → View PDF**. | Inspect the timeline and draft. Nothing is submitted automatically. |
| 5 | Log out and sign in as `bob`. Then use `admin` to assign the case to `analyst`. | Another user cannot see the owner's case. The assigned analyst can inspect it. |
| 6 | Switch to Telugu or Hindi during a payment review. Try **Read warning aloud** and **Replay onboarding**. | Check that the entered UPI ID stays unchanged. Speech requires an installed voice pack. |

## Testing and Validation

Run each block from the repository root after installing dependencies. Use synthetic inputs only.

### Backend regression and NFR checks

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/test_feature_validation.py --ignore=tests/test_e2e.py
Pop-Location
```

### Android JVM and emulator tests

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
Push-Location android
.\gradlew.bat :app:testDebugUnitTest :app:assembleDebug :app:assembleDebugAndroidTest
& $adb install -r app/build/outputs/apk/debug/app-debug.apk
& $adb install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
Pop-Location
$runner = "com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks"
& $adb shell am instrument -w -e mode locales $runner
& $adb shell am instrument -w -e mode r5 $runner | Set-Content -Encoding utf8 ..\r5.log
```

### Full synthetic evaluation

Run in a disposable copy if you need to preserve the submitted results. The runner rewrites the JSON and Markdown reports. It imports the Android R5 evidence from `r5.log` in the parent of the repository. Missing device evidence produces blocked R5 rows. Use fresh logs from the matching build.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m tests.run_validation
Pop-Location
```

To inspect prediction disagreements directly, run `.\.venv\Scripts\python.exe -m pytest -q tests/test_feature_validation.py tests/test_e2e.py` from the backend directory. The evaluation includes known disagreements and abstentions.

### Full pytest suite and optional checks

From `backend/`, run the following in an activated Python 3.12 environment. The full suite includes the prediction checks, so its result differs from the regression count below.

```bash
python -m pytest tests/ -v
```

If installed in a separate review environment, `pytest-cov` and `pip-audit` can collect coverage and dependency findings. These tools are optional. No coverage threshold or audit outcome is claimed here.

```bash
python -m pytest tests/ --cov=app --cov-report=term-missing --cov-report=html
python -m pip_audit -r requirements.txt
```

### Evidence checklist

- Record the branch, commit, operating system, Python version, SDK, emulator or device, and APK checksum.
- Retain the exact synthetic inputs, model output, test logs, failure counts and latency samples.
- Capture health and readiness separately. For a Docker run, retain the build and startup logs after removing sensitive values.
- Verify the saved PDF by reopening it. Record the evidence hash result separately from the preview.
- Record speech playback in the selected language separately from checking the translated text.

## Measured Results

The table summarizes the recorded validation run. Running the nine examples above does not repeat the full benchmark.

| Check | Recorded outcome |
|---|---|
| Backend regression and NFR suite | 413 passed, one deprecation warning |
| Android JVM suite | 44 passed |
| Android emulator | API 35, protected workflow, offline fallback and language switching at 360 dp exercised |
| 2,500 scheduled scenarios | 2,020 passed · 232 failed · 248 unknown |
| Integrated API workflows | 100 completed · 87 correct decisions |
| Classification counts | 50 true positives · 13 false positives · 37 true negatives · 0 false negatives |
| Synthetic precision | **79.37%** against an 85% target |
| Recall / F1 / accuracy | 100% / 88.50% / 87.00% |
| Backend payment latency | 150.35 ms p95 across 100 in-process requests |
| Connected Android payment | 1,779.42 ms for one observation. Device p95 remains unverified. |

The evaluation includes 2,100 feature scenarios, 100 integrated payments and 300 functional checks across R3–R5. The integrated set contains 50 scam and 50 normal cases. High and critical decisions count as positive. The 13 false alarms are the main reason precision missed the target. These results describe a synthetic benchmark and cannot establish real-world fraud detection accuracy.

[Detailed scorecards](R5_NFR_RESULTS.md) · [Per-case results](VALIDATION_RESULTS.json) · [Frozen fixtures](backend/tests/fixtures/validation_cases.json)

## Security and Evidence Integrity

- The protected workspace uses Argon2id password hashes, short-lived JWTs, role checks and owner-scoped access.
- AES-GCM protects stored evidence. SHA-256 verification detects changes to the stored bytes. It cannot prove that the original claim was truthful.
- Use fictional details only. Never enter a real PIN, password, OTP or bank record. Exported PDFs and copied drafts leave the protected workspace.
- The official R5 web experience, accessibility scanner, speech playback across all voice packs, physical-device performance and Docker startup remain unverified. The submitted interface is native Android.
- The prototype provides investigation support. It does not authorize transactions or provide a guarantee of safety.


