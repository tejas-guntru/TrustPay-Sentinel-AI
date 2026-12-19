# TrustPay Sentinel AI — Native Android scaffold

This is a native Java Android app using Android SDK widgets. It does **not** embed or depend on the earlier React website. It is designed for Android 7.0+ (API 24) and compiled with Android SDK 35. Target SDK 34 is used for the local prototype; production publication requirements must be reviewed separately.

## Run in Android Studio

1. Open Android Studio and choose **Open**.
2. Select the `android` directory (not the repository root).
3. Use the bundled JDK 21, select SDK 35 and allow Gradle sync.
4. Connect a test phone with USB debugging, or run an Android emulator.
5. Press **Run**. The Android Studio build is separate from the manually compiled and signed preview APK; if Android reports a mismatched signature, uninstall the preview first (this clears its local demo data) and then install the Studio build.

From PowerShell at this directory, an alternative build command is `.\gradlew.bat assembleDebug`. Android Studio generates `local.properties` pointing at your SDK; do not commit it.

## Working native demo

- Home dashboard with module shortcuts and local analysis counts.
- Native Analyze form. Load a fictional refund scam and analyze it using offline starter rules. The result includes the score, matched rules and missing evidence.
- Native analysis history stored on the device; clear it from Settings.
- Simulated independent verification and cancellation; no payment moves.
- Local complaint draft with clipboard copy; no real report submission.
- English, Telugu and Hindi warning text, Android TTS voice attempt, and replayable four-step onboarding.
- A local-only FastAPI connection option for the existing backend.

## Expanded input screens (v0.2.0)

- R1: manual UPI validation, amount, note, detailed intent, source, context, claimed sender and native document-picker options for QR image, screenshot and invoice.
- R2: history is collected automatically by R1; no duplicate customer form. Illustrative graph and the required evaluation inputs remain labeled previews.
- R3: related request selection, complaint category, description, date/time picker, amount requested, simulated loss, conditional transaction reference, optional phone/message, evidence selection and consent. The output is a local fictional draft only.
- R4: sign-in/registration validation preview, investigator review inputs and administrator inputs. Credentials are not sent or saved; no real roles or permissions are granted.
- R5: English, Telugu and Hindi warning preview, enable/disable voice, speech speed, text size and replayable onboarding. Preferences persist locally.
- Innovations: signed-invoice input and appeal input previews. No cryptographic or case verification is performed.
- NFR: developer-only configuration and evaluation input preview; no tests are run from the app.

File selection uses Android's system document picker and only shows the selected filename. It does not read, upload, decode, OCR, or verify document contents. QR decoding remains pending, so a manually entered fictional UPI ID is required. The optional existing FastAPI connection still uses its starter request schema; extra native input metadata does not turn the scaffold into a complete detection system.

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

## Placeholders for team members

| Owner | Native screen / module | Remaining work |
|---|---|---|
| Frontend | Android views | Improve accessible interaction, test device layouts, complete graphic/UI polish |
| Backend | Local FastAPI mode | Authenticated persistence and future detection |
| R1 | Analyze + assessment | QR scanner, history, validated feature fusion and calibration |
| R2 | Journey intelligence | Computed graph, escalation logic and held-out evaluation |
| R3/R4 | Evidence, community, investigator, admin, registration | Actual PDF, integrity manifest, moderation, JWT, RBAC, audit and rate limits |
| R5/NFR | Settings, warning voice, onboarding | Full translations and audio fallback, device and performance tests |

**No real accounts, bank integrations, real payment transfers, fraud probability estimates or verified government integrations.** Use only fictional requests and do not put actual account/OTP/PIN data into this app.
