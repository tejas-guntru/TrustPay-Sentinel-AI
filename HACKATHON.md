# TrustPay Sentinel AI | R1–R4 local review

Use only fictional inputs on a trusted local machine. This is an opt-in development prototype. No payments, external blocking, bank queries or complaint submissions occur. The ordinary app tabs still include older offline previews. Use **Protected demo workspace** on Home for this flow.

## Run

Use PowerShell from the repository with Python 3.12, Android SDK platform-tools and one authorized test phone or emulator. The existing backend environment has the dependencies. On a fresh clone first run `py -3.12 -m venv backend\.venv`.

~~~powershell
Set-Location C:\Users\tallu\TrustPay-Sentinel-AI
& .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
& .\backend\.venv\Scripts\python.exe -m pip check
$adb="$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adb install -r .\android\app\build\outputs\apk\debug\app-debug.apk
& $adb reverse tcp:8000 tcp:8000
.\backend\demo.ps1
~~~

Keep the terminal open and private. The script generates random independent keys, migrates a fresh temporary SQLite file to 0003_incidents, runs `python -m app.security.demo` and starts Uvicorn on loopback. It prints four disposable passwords in the interactive terminal. Each new launch starts a different database. Previous encrypted data cannot be recovered without the previous keys. SQLite files may remain in the Windows temporary directory. Stop with Ctrl+C and remove forwarding using `& $adb reverse --remove tcp:8000`. Never enable this environment on a public listener.

To build from android use JDK 21 with `.\gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest`. From backend run `.\.venv\Scripts\python.exe -m pytest -q`, `.\.venv\Scripts\python.exe -m tests.evaluate_workbook` and `.\.venv\Scripts\python.exe -m app.detection_models.training`. Set LAB_EXPORT to 1 for the lab test to regenerate sample-incident.pdf.

## Demonstrate

1. Sign in as alice. Try the familiar transfer and 20× transfer, then refund, Telugu, swapped QR, hospital, receipt and no history. Show model details for individual results and evidence gaps. Return via My dashboard. Custom forms use Phase 2 validation. While signed in as a user the protected submission uses localhost via adb reverse.
2. Select Start refund journey. Add the three demands in order. Show each updated score, the warning and the timeline. Tap Evidence vault and verify an item against an altered in-memory copy. A reported cancellation is an optional user statement.
3. Return to the incident. Open Incident reports, generate, view and export using Android's document picker. Copy the draft only if needed. No submission is made. PDF preview uses the app cache temporarily. Exports and copied text leave app protection.
4. Log out from My dashboard. Compare bob's case list to alice's. Sign in as admin, choose Cases and reports and assign the incident to the seeded analyst. The admin sees references, account controls and audits. Sign in as analyst to inspect the assigned report or add the predefined independent-verification note. Assignment is limited to the seeded analyst.
5. Account status and role changes invalidate sessions. Each login replaces the previous session. Tokens expire after 30 minutes and are encrypted in activity memory using Android Keystore. Restarting the app requires signing in.

## API

Interactive OpenAPI is available at http://127.0.0.1:8000/docs during the demo. Existing /api/analyze stays compatible. The protected routes below share /api/lab and require Authorization Bearer except login.

| Method and path | Body or result |
|---|---|
| POST /login | name, password → token, role |
| GET /me and POST /logout | Current account and revocation |
| POST /analyze | sample or envelope (Phase 2 v1.0), optional case UUID to append |
| GET /cases and GET /cases/{id} | Scoped history, journey, inventory, latest models, report IDs |
| POST /verify/{id} | Stored digest comparison and disposable altered copy |
| POST /cases/{id}/notes | note equals reported_cancelled for owners or verify_independently for assigned analysts |
| POST /cases/{id}/reports | Empty object or loss_minor in paise |
| GET /reports/{id}/pdf | PDF stream |
| GET /admin | Demo account and audit metadata |
| POST /admin/{id}/assign | Assign case to seeded analyst |
| POST /admin/{id}/account | active and role (user or analyst) |

Sample keys are friend, spike, direction, refund, telugu, qr, hospital, receipt, cold, contact, fee, collect, further, rent and food. For the four-step sequence pass the first response id as case on subsequent submissions. Journey and session share a UUID. Cases are bounded to 24 observations. Related observations use recipient HMAC lookup or the synthetic conversation reference within one hour. The displayed index takes the highest available component score and supported escalation floor. Evidence coverage is the sum of observed signal weights. Missing groups are excluded from scoring. All values are uncalibrated.

## Limits and evaluation

The existing local workbook fixture supplies the scenarios. Numeric acceptance uses original ranges, even where the new bands differ from the workbook names. The risk harness uses manually structured observations, including burst context and unexplained value. These development cases cannot estimate production accuracy. See acceptance.json and metrics.json. Two standard failures remain (UNS-099 and UNS-119), two are blocked (SUP-018 cold start and SUP-032 external blacklist). Intervention comparisons on all 20 edge scenarios remain blocked. G2, G6 and G8 still trigger indicators.

Only the supplied synthetic conversation saves exact messages. Other inputs retain selected metadata and findings, without original images, raw transcripts or arbitrary private text. Hashes protect the stored representation, not the source's authenticity. Only the protected workspace uses these access controls. The temporal model covers a subset of event types and cues. It does not infer payment settlement. There is no automatic data retention cleanup, production identity provider, login throttling, external security assessment or production key management. Do not enter real financial data.
