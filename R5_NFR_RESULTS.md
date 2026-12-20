# TrustPay Sentinel AI • Release validation

**Release on hold.** Synthetic evaluation only. No payments, production identity, bank queries or external filings.

Scheduled 2,500 · executed 2,500 · passed 2,020 · failed 232 · unknown 248 · blocked 0.
Successful scenarios across the entire schedule 80.80%. Functional checks are excluded from fraud metrics.

## Integrated decision quality
100/100 API workflows completed. High or critical (score above 50) is the preselected positive decision. The 50 scam and 50 normal inputs use independent synthetic payment notes.
TP 50 · FP 13 · TN 37 · FN 0. Precision 79.37% against ≥85%. Recall 100.00%, F1 88.50%, accuracy 87.00%, coverage 100.00%.
Payment request p95 150.35 ms against <1,500 ms in process. Device transport requires a separate benchmark.

## Feature scorecard
Each row has 50 SCAM and 50 NORMAL cases. Indicator metrics use independent feature targets. Intent uses exact multiclass matches. Absent metrics are undefined. Adjusted accuracy divides correct outcomes by all 100 cases. The final row evaluates end-to-end decisions.

|Feature|TP/FP/TN/FN|Precision|Recall|F1|Accuracy|Specificity|FPR|FNR|Coverage|Adjusted|Unknown|Blocked|Mean ms|p95 ms|Status|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|3.1 Payment intent|—|—|—|—|—|—|—|—|100.00%|100.00%|0|0|9.67|16.47|PASS|
|3.2 Contradiction|45/0/55/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|5.78|7.34|PASS|
|3.3 Familiarity|0/0/70/0|—|—|—|100.00%|100.00%|0.00%|—|70.00%|70.00%|30|0|51.99|109.43|PARTIAL|
|3.4 Amount anomaly|55/45/0/0|55.00%|100.00%|70.97%|55.00%|0.00%|100.00%|0.00%|100.00%|55.00%|0|0|65.56|94.85|FAIL|
|3.5 Message|39/15/28/8|72.22%|82.98%|77.23%|74.44%|65.12%|34.88%|17.02%|90.00%|67.00%|10|0|4.28|4.81|FAIL|
|3.6 Multilingual|39/12/29/6|76.47%|86.67%|81.25%|79.07%|70.73%|29.27%|13.33%|86.00%|68.00%|14|0|4.08|4.51|FAIL|
|3.7 QR threat|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|3.51|5.18|PASS|
|3.8 URL indicators|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|2.08|2.32|PASS|
|3.9 Merchant identity|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|7.52|11.23|PASS|
|3.10 Behaviour|50/25/25/0|66.67%|100.00%|80.00%|75.00%|50.00%|50.00%|0.00%|100.00%|75.00%|0|0|62.38|97.43|FAIL|
|3.11 Reputation|40/0/40/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|80.00%|80.00%|20|0|5.94|9.92|PARTIAL|
|3.12 Receipt|30/0/0/0|100.00%|100.00%|100.00%|100.00%|—|—|0.00%|30.00%|30.00%|70|0|5.03|7.36|PARTIAL|
|3.13 Purpose|25/0/27/9|100.00%|73.53%|84.75%|85.25%|100.00%|0.00%|26.47%|61.00%|52.00%|39|0|12.34|22.44|FAIL|
|3.14 Voice transcript|39/19/20/8|67.24%|82.98%|74.29%|68.60%|51.28%|48.72%|17.02%|86.00%|59.00%|14|0|9.71|15.10|FAIL|
|risk Provisional contribution|50/17/33/0|74.63%|100.00%|85.47%|83.00%|66.00%|34.00%|0.00%|100.00%|83.00%|0|0|35.83|70.21|FAIL|
|fraud Fraud prototype|50/15/4/0|76.92%|100.00%|86.96%|78.26%|21.05%|78.95%|0.00%|69.00%|54.00%|31|0|31.71|44.39|FAIL|
|graph Pattern discovery|20/0/50/30|100.00%|40.00%|57.14%|70.00%|100.00%|0.00%|60.00%|100.00%|70.00%|0|0|7.96|10.22|FAIL|
|cluster Activity clusters|40/10/30/0|80.00%|100.00%|88.89%|87.50%|75.00%|25.00%|0.00%|80.00%|70.00%|20|0|9.40|12.69|FAIL|
|account Account activity|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|97.50|136.40|PASS|
|history Analysis history|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|61.76|97.34|PASS|
|journey journey|50/0/50/0|100.00%|100.00%|100.00%|100.00%|100.00%|0.00%|0.00%|100.00%|100.00%|0|0|0.10|0.25|PASS|
|integrated integrated|50/13/37/0|79.37%|100.00%|88.50%|87.00%|74.00%|26.00%|0.00%|100.00%|87.00%|0|0|775.91|1129.14|FAIL|

Intent is exact class agreement. Familiarity measures unfamiliar recipients. Journey measures linked warnings within the temporal window. Fraud uses FRAUD versus LEGIT. Other indicator models use a score of at least 60. REVIEW, missing evidence, cluster noise and ambiguous output abstain. Model scores are uncalibrated. The integrated row reports full workflow duration, including sign-in and evidence checks.

## Timing
Milliseconds, nearest-rank percentiles. Concurrent batches each submit one request per client. CPU measures process time relative to one core. Error counts include deliberate adverse responses. No latency trimming. A single device observation cannot establish a percentile.

|Scope|N|Min|Mean|Median|p95|p99|Max|Timeouts|Errors|Requests/s|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|analyze|100|38.58|82.72|65.06|150.35|465.50|736.12|0|0|12.09|
|verify|85|6.65|35.13|31.45|83.16|115.27|115.27|0|15|28.47|
|reports|75|14.47|39.50|31.68|102.47|152.87|152.87|0|5|25.32|
|PDF generation|60|20.58|61.19|47.47|152.55|248.29|248.29|—|—|16.34|
|journey|100|0.01|0.10|0.04|0.25|0.48|2.74|—|—|10452.16|
|inference|2000|1.32|24.70|8.51|90.78|117.10|229.66|—|—|40.48|
|1 clients|1|93.45|93.45|93.45|—|—|93.45|0|0|10.59|
|5 clients|5|85.60|322.10|347.47|489.62|489.62|489.62|0|0|10.06|
|10 clients|10|124.30|412.77|389.68|710.21|710.21|710.21|0|0|13.92|
|Android payment|1|1779.42|1779.42|1779.42|—|—|1779.42|—|—|0.56|
|Offline engine|1|14.34|14.34|14.34|—|—|14.34|—|—|69.76|

First app initialization after imports and seed preparation took 1573.52 ms. First payment took 101.50 ms.
Analyze includes ASGI request parsing, extraction, applicable engines, risk, persistence and response serialization. Inference includes preparation. Journey measures correlation in memory. Reports measures PDF retrieval. Rates outside concurrent batches are reciprocal mean service times.

{'os': 'Windows-11-10.0.26300-SP0', 'python': '3.12.13', 'cpu': 'Intel64 Family 6 Model 154 Stepping 4, GenuineIntel', 'threads': 12, 'mode': 'ASGI TestClient, SQLite, serial except explicit load; emulator R5', 'epoch': 1797752184.6951091, 'wall_seconds': 263.5501652, 'cpu_one_core_pct': 128.21325676027314, 'peak_working_set_bytes': 308875264}

Fixture SHA-256 `33ac0e2e8245681a140bd7f6b91a1b39bbbec27997674d43bd1e33698bb683b3`.

## Functional checks
Each group contains 50 valid and 50 adverse cases.
- R3 • 100 pass, 0 fail, 0 blocked.
- R4 • 100 pass, 0 fail, 0 blocked.
- R5 • 100 pass, 0 fail, 0 blocked.

## Android and regression evidence

The baseline passed 406 backend tests. After the SQLite correction, 413 passed including three load checks, production lab exclusion and three unsupported-language rejections with one Starlette deprecation warning. Android debug and test APKs built using JDK 21. All 44 JVM tests passed. Installed on emulator-5554, Android API 35. The protected UI exercised a weekly payment and a separate refund sequence, switched languages, verified evidence, rendered a PDF and logged out. The normal UI flow checked arrival at the evidence screen. Authorization assertions are API-level. No physical phone was attached.

|Device trace|Observed result|
|---|---|
|offline-final.log|PASS offline (Backend unreachable) offlineMs=14.335569|
|timeout.log|PASS timeout|
|locales.log|PASS locales width=448|
|locales-small.log|PASS locales width=360|
|emulator.log|PASS lab friendMs=1779.424475|

The 360 dp emulator run checks navigation and language persistence at phone width. It does not certify the official web layout. PDF generation uses the successful report request immediately preceding PDF retrieval. The first offline assertion was corrected separately.

## Failed scenario IDs
- 3.4 • 3.4-009, 3.4-019, 3.4-029, 3.4-039, 3.4-049, 3.4-051, 3.4-052, 3.4-053, 3.4-054, 3.4-056, 3.4-057, 3.4-058, 3.4-059, 3.4-061, 3.4-062, 3.4-063, 3.4-064, 3.4-066, 3.4-067, 3.4-068, 3.4-069, 3.4-071, 3.4-072, 3.4-073, 3.4-074, 3.4-076, 3.4-077, 3.4-078, 3.4-079, 3.4-081, 3.4-082, 3.4-083, 3.4-084, 3.4-086, 3.4-087, 3.4-088, 3.4-089, 3.4-091, 3.4-092, 3.4-093, 3.4-094, 3.4-096, 3.4-097, 3.4-098, 3.4-099
- 3.5 • 3.5-002, 3.5-007, 3.5-012, 3.5-017, 3.5-022, 3.5-027, 3.5-032, 3.5-042, 3.5-051, 3.5-058, 3.5-068, 3.5-071, 3.5-074, 3.5-078, 3.5-081, 3.5-084, 3.5-088, 3.5-089, 3.5-091, 3.5-094, 3.5-098, 3.5-099, 3.5-100
- 3.6 • 3.6-002, 3.6-007, 3.6-032, 3.6-037, 3.6-042, 3.6-047, 3.6-058, 3.6-061, 3.6-068, 3.6-078, 3.6-081, 3.6-088, 3.6-091, 3.6-092, 3.6-094, 3.6-098, 3.6-099, 3.6-100
- 3.10 • 3.10-052, 3.10-054, 3.10-056, 3.10-058, 3.10-060, 3.10-062, 3.10-064, 3.10-066, 3.10-068, 3.10-070, 3.10-072, 3.10-074, 3.10-076, 3.10-078, 3.10-080, 3.10-082, 3.10-084, 3.10-086, 3.10-088, 3.10-090, 3.10-092, 3.10-094, 3.10-096, 3.10-098, 3.10-100
- 3.13 • 3.13-009, 3.13-019, 3.13-029, 3.13-035, 3.13-036, 3.13-037, 3.13-038, 3.13-039, 3.13-049
- 3.14 • 3.14-002, 3.14-007, 3.14-012, 3.14-017, 3.14-022, 3.14-027, 3.14-032, 3.14-042, 3.14-051, 3.14-058, 3.14-061, 3.14-068, 3.14-071, 3.14-078, 3.14-081, 3.14-082, 3.14-084, 3.14-088, 3.14-089, 3.14-090, 3.14-091, 3.14-092, 3.14-094, 3.14-096, 3.14-098, 3.14-099, 3.14-100
- risk • risk-051, risk-058, risk-068, risk-071, risk-074, risk-078, risk-081, risk-084, risk-088, risk-089, risk-090, risk-091, risk-092, risk-094, risk-098, risk-099, risk-100
- fraud • fraud-051, fraud-058, fraud-068, fraud-071, fraud-074, fraud-078, fraud-081, fraud-084, fraud-088, fraud-089, fraud-091, fraud-094, fraud-098, fraud-099, fraud-100
- graph • graph-001, graph-002, graph-003, graph-004, graph-005, graph-006, graph-007, graph-008, graph-009, graph-010, graph-021, graph-022, graph-023, graph-024, graph-025, graph-026, graph-027, graph-028, graph-029, graph-030, graph-041, graph-042, graph-043, graph-044, graph-045, graph-046, graph-047, graph-048, graph-049, graph-050
- cluster • cluster-081, cluster-082, cluster-083, cluster-084, cluster-085, cluster-086, cluster-087, cluster-088, cluster-089, cluster-090
- integrated • integrated-053, integrated-056, integrated-057, integrated-063, integrated-066, integrated-067, integrated-069, integrated-076, integrated-083, integrated-086, integrated-087, integrated-093, integrated-096

Unknown and blocked records, actual results, timing and errors are indexed by case ID in VALIDATION_RESULTS.json.

## Scope and acceptance gaps

- R1 partial. The synthetic decision precision target failed. Twelve false positives scored 75 and one scored 67. Review refund confirmations, appliance deliveries and consultation payments for over-weighted message cues. Review the false positives before using any automatic intervention. Unfamiliar recipients, graph hubs, cluster membership, lexical signals and amount outliers are indicators only. No independent bank, settlement, blacklist or merchant verification. No calls were recorded or links visited.
- R2 partial. Direct correlation covers ordered events, separated references, time gaps, increasing demands and warning generation. API payments each create one new case. The emulator separately exercises the four-event refund journey. The scheduled API cases do not each replay a six-stage journey or a language selection. No synthetic history was injected through public requests. The recipient engine can return insufficient evidence.
- R3 partial. Encrypted database storage, modified ciphertext and hash, ownership, timeline, complaint draft, PDF generation, retrieval and a renderer exception were exercised. Truncated JSON represents a broken request body. File picker export, actual transport interruption and forensic authenticity are outside this evidence. A hash match establishes byte integrity only. The harness explicitly requests a report after positive decisions, including false alarms. No external complaint is sent.
- R4 partial. Disposable Argon2id accounts, JWT expiry and invalidation, logout, reauthentication, owner and analyst access, cross-user denials, throttling and admin checks used the existing protected development routes. Reauthentication replaces a session. No refresh-token endpoint was assumed. The Android lab uses its existing protected session mechanism. No production security clearance, exhaustive secret audit or device compromise testing is implied.
- R5 partial. HWA26-XDS4 Phase 2 explicitly requires a web app in English, Telugu and Hindi, spoken results, a 360 px layout without horizontal scroll, Lighthouse ≥90 or no critical scanner issues, and replayable first-run guidance of at most five steps. The submitted client is native Android. All six language names use native scripts. The new four-step guide is localized. R5 tests switch from English to Telugu, Hindi, Tamil, Kannada and Marathi over ten labels. Adverse runs switch twice with simple mode and 1.5× app text. They check stored preference, preserved sample UPI, translated labels and isolated 300 dp text layout. These are component workflows. They do not establish translation completeness, actual glyph quality, system font scaling, all touch targets or clipping across every screen. Main action height is 48 dp. Session continuity was exercised by switching during the signed-in journey.
- Web UI, physical USB, scanner, TTS audio and missing-pack behavior, full process restart, large system font, forensic hash preservation through every view and human review of translations remain unverified. Android reads a general safety warning. The analysis language contract accepts en, te and hi. Tamil, Kannada and Marathi are interface languages only. The API rejected all three with HTTP 422. Its generic error lacks a language-specific explanation. Regional cases use synthetic mixed and transliterated content. Voice analysis uses supplied transcripts.
- Synthetic templates share contextual factors. Some feature cases reuse baseline patterns. Feature labels do not represent independently adjudicated real fraud. The first fixture draft exceeded the history limit and triggered privacy checks. Synthetic terms, URL examples and event counts were corrected before the final run. Targets were preserved and models were not tuned. Keep the original 150-case workbook as a separate benchmark.
- SQLite initially returned HTTP 503 on concurrent lab writes. A per-application async lock now serializes lab POSTs before opening SQLite transactions. This covers one process. PostgreSQL and multi-worker load require separate validation. Device latency samples are too few for meaningful tails. The first offline probe used the default endpoint and failed. A closed loopback port reproduced fallback and exposed a stale test label. The final check verifies the returned analysis source.
- Docker BLOCKED. No Docker CLI on this machine. Container build, migration, persistence, network access and health have not been proven. Production is the default. Lab endpoints require explicit development opt-in and retain their loopback or HTTPS guard. Docker bridge clients may get 403 even on host loopback. Use the host-only test harness for device tests. Never expose the lab externally.
- Release gate remains closed. Priorities are reducing false alerts on separate development data, testing an untouched external holdout, verifying the official accessibility scope, testing production security controls, and exercising Docker with PostgreSQL and SQLite.

## Reproduction in PowerShell

Run from the publish-sentinel checkout. The existing Python environment was reused. For a new installation create a 3.12 venv and install backend/requirements.txt. Keep the frozen fixture in place. Recreate it only with python -m tests.test_feature_validation. The runner records failed predictions as data. Pytest assertions on the feature and workflow files intentionally fail where predictions disagree.

```powershell
$py = "C:\Users\tallu\TrustPay-Sentinel-AI\backend\.venv\Scripts\python.exe"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$env:JAVA_HOME = "$env:LOCALAPPDATA\Temp\trustpay-jdk21\jdk-21.0.13.1+2"
$adb = "$env:ANDROID_HOME\platform-tools\adb.exe"
Set-Location android
.\gradlew.bat --offline :app:testDebugUnitTest :app:assembleDebug :app:assembleDebugAndroidTest
& $adb -s emulator-5554 install -r app/build/outputs/apk/debug/app-debug.apk
& $adb -s emulator-5554 install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
foreach ($mode in 'r5','timeout','locales') {
    & $adb -s emulator-5554 shell am instrument -w -e mode $mode com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks | Set-Content -Encoding utf8 "../../$mode.log"
}
# Only on the test emulator with 480 dpi and no prior size override
try {
    & $adb -s emulator-5554 shell wm size 1080x2400
    & $adb -s emulator-5554 shell am instrument -w -e mode locales com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks | Set-Content -Encoding utf8 ../../locales-small.log
} finally { & $adb -s emulator-5554 shell wm size reset }
Set-Location ../backend
& $py -m tests.test_nfr emulator-5554 | Tee-Object ../../emulator.log
& $adb -s emulator-5554 shell am instrument -w -e mode offline -e origin http://127.0.0.1:38974 com.trustpay.sentinel.test/com.trustpay.sentinel.IntegrationChecks | Set-Content -Encoding utf8 ../../offline-final.log
& $py -m pytest -q --ignore=tests/test_feature_validation.py --ignore=tests/test_e2e.py
& $py -m tests.run_validation
& $py -m tests.run_validation --report
Set-Location ..
```

Run against a disposable emulator. Test output files in the checkout's parent are used to attach device evidence. Do not reuse stale logs. The existing protected app uses localhost with ADB reverse. The separate standard emulator origin is http://10.0.2.2:8000. For a single authorized USB test device use adb reverse tcp:8000 tcp:8000 with the host loopback service.

## Docker commands for a Docker-enabled host

Provide distinct random RECIPIENT_HMAC_KEY and ANALYSIS_IDEMPOTENCY_KEY via the host secret store. Preserve them between restarts. Optionally set DATABASE_URL for PostgreSQL. The named volume retains SQLite data. For explicit local lab configuration set ENVIRONMENT=development, TRUSTPAY_LAB=1 and independent LAB_SIGN and LAB_SEAL values of 32 random bytes hex-encoded. No accounts are automatically provisioned.

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=50 backend
Invoke-RestMethod http://127.0.0.1:8000/api/health
docker compose down
```

