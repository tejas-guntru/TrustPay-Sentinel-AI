# TrustPay Sentinel AI — Evidence Traceability Matrix

**HackWithAditya 2026 · Grand Finale · Phase 2**  
**Team code:** `HWA26-XDS4`  
**Repository:** https://github.com/tejas-guntru/TrustPay-Sentinel-AI  
**Evidence package reviewed:** technical documentation PDF, root README, source-code ZIP, screenshots ZIP and public repository link.

> **Purpose:** This file maps each requirement to the implementation files, test files/results, screenshot evidence and demo-video timestamps. Paths are relative to the repository root unless stated otherwise.

## 1. Evidence package and review status

| Item | Received | Review status |
|---|---:|---|
| Technical documentation | Yes — `HWA26-XDS4_docs (5).pdf` | Reviewed; 17 pages |
| README | Yes — `README.md` | Reviewed |
| Source code | Yes — `TrustPay-Sentinel-AI-main.zip` | Archive inspected; source and test paths checked |
| GitHub repository | Yes | Link supplied; repository path structure cross-referenced |
| Screenshots | Yes — `screenshots-20261220T081757Z-1-001.zip` | Archive inspected; 29 image files listed |
| Demo video | **Not received** | Video timestamps cannot yet be filled in |

The screenshot archive contains 29 files. The filenames are referenced below exactly as supplied, under `screenshots/`. The code ZIP contains Android Java source, backend Python source, backend tests, Android JVM tests and Android instrumentation tests.

## 2. Status legend

- **Verified in source** — the referenced implementation file exists in the supplied code archive.
- **Test reference found** — a relevant automated test file exists. This does not by itself prove that the test was run successfully in this review.
- **Reported result** — a result stated in the supplied technical report or README; not independently rerun as part of preparing this map.
- **Screenshot available** — a matching image filename exists in the supplied screenshots archive.
- **Video pending** — no demo video was supplied, so no timestamp is asserted.
- **Gap / limitation** — a documented limitation or evidence still needed for a complete claim.

## 3. Requirement-to-evidence matrix

### R1 — Payment request analysis and risk assessment

**Requirement summary:** Analyze a payment request using the stated purpose, recipient, requested action, amount and available context. Explain contradictory or unusual signals and provide a risk result and recommended next step.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `backend/app/detection_models/runner.py`; `backend/app/detection_models/classifiers.py`; `backend/app/detection_models/anomalies.py`; `backend/app/detection_models/familiarity.py`; `backend/app/detection_models/context_score.py` |
| Input processing / pipeline | `backend/app/processing/extract.py`; `backend/app/processing/history.py`; `backend/app/processing/pipeline.py`; `backend/app/contracts/features.py`; `backend/app/contracts/inputs.py` |
| API entry points | `backend/app/api/routes/analysis.py`; `backend/app/api/routes/lab.py` |
| Android UI / client | `android/app/src/main/java/com/trustpay/sentinel/ReviewScreen.java`; `InputForms.java`; `RiskEngine.java`; `network/ApiClient.java`; `network/ModelReview.java` |
| Relevant backend tests | `backend/tests/test_detection.py`; `backend/tests/test_analysis.py`; `backend/tests/test_feature_validation.py`; `backend/tests/test_e2e.py` |
| Relevant Android tests | `android/app/src/test/java/com/trustpay/sentinel/LocalInputTest.java`; `android/app/src/test/java/com/trustpay/sentinel/network/ModelReviewTest.java`; `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` (model/live modes) |
| Screenshots | `screenshots/R1.jpeg`; `screenshots/Analysis.jpg`; `screenshots/Inputs.jpg`; `screenshots/risk score.jpg`; `screenshots/Risk Scoring.png`; `screenshots/User Intent.png`; `screenshots/Payment Verification.png`; `screenshots/Unusual Activities.png`; `screenshots/Unfamiliar Behaviour.png` |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | Technical report pp. 11–13 reports 100 integrated synthetic payment workflows: 50 scam cases flagged, 13 normal cases flagged, 37 normal cases not flagged, and 0 scam cases missed. Reported precision is 79.37%, recall 100%, F1 88.50%, accuracy 87.00%. |
| Limitation to disclose | Precision is below the 85% target; the reported sample is synthetic and balanced. Do not present the risk score as a probability or a guarantee of safety. |

### R2 — Scam journey detection and relationship analysis

**Requirement summary:** Correlate related observations into a time-ordered incident, identify repeated or escalating demands, show linked evidence and recommend an intervention.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `backend/app/services/journey.py` |
| Supporting graph / model code | `backend/app/detection_models/runner.py`; `backend/app/detection_models/classifiers.py`; `backend/app/database/models/graph_edge.py`; `backend/app/database/models/scam_event.py` |
| API / persistence | `backend/app/api/routes/lab.py`; `backend/app/database/repositories/analysis_repository.py`; `backend/app/contracts/interventions.py`; `backend/app/contracts/evidence.py` |
| Android UI | `android/app/src/main/java/com/trustpay/sentinel/Studio.java`; `Lab.java`; `ReviewScreen.java` |
| Relevant tests | `backend/tests/test_lab.py`; `backend/tests/test_e2e.py`; `backend/tests/test_detection.py` |
| Android instrumentation | `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` (lab mode) |
| Screenshots | `screenshots/R2.jpeg`; `screenshots/Intelligent Pattern Fraud Detection.png`; `screenshots/Known Patterns.png`; `screenshots/Suspicious Activity.png`; `screenshots/Analysis.jpg` |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | Technical report p. 3 describes the synthetic refund sequence and protected regression expectation: four timeline entries, six links, stage-five intervention, pause recommendation and duplicate-request handling. |
| Limitation to disclose | The report p. 13 records graph discovery at 20/50 expected positives, with 30 missed patterns. Similar wording alone is not proof of escalation. |

### R3 — Evidence vault, integrity verification and incident reporting

**Requirement summary:** Preserve incident evidence, verify original versus altered evidence, construct an incident timeline and generate a report/PDF preview.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `backend/app/api/routes/lab.py`; `backend/app/contracts/evidence.py`; `backend/app/database/models/evidence.py`; `backend/app/database/models/fraud_report.py` |
| Supporting persistence / security | `backend/app/database/repositories/analysis_repository.py`; `backend/app/services/session_manager.py`; `backend/app/core/config.py` |
| Android UI / report flow | `android/app/src/main/java/com/trustpay/sentinel/Lab.java`; `Studio.java`; `MainActivity.java` |
| Relevant backend tests | `backend/tests/test_lab.py`; `backend/tests/test_e2e.py`; `backend/tests/test_database.py`; `backend/tests/test_repositories.py` |
| Relevant Android tests | `android/app/src/test/java/com/trustpay/sentinel/network/ApiTest.java`; `RecoveryTest.java`; `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` (lab mode) |
| Screenshots | `screenshots/R3.jpeg`; `screenshots/Proof Of Purpose.png`; `screenshots/History.jpg` |
| Additional screenshot evidence | Technical report pp. 8–9 includes earlier evidence-vault and PDF-preview captures, but the current ZIP does not include files named `vault.png` or `report-preview.png`. Use the available `R3.jpeg` only where its content visibly supports the claim. |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | Technical report pp. 8 and 10 reports verification of original versus altered evidence and PDF rendering/preview tests. |
| Limitation to disclose | The report states that export through the Android file picker and reopening the saved file still require separate confirmation. A preview is not proof of a successfully exported, reopened PDF. |

### R4 — Authentication, authorization and security

**Requirement summary:** Protect user sessions and incident records; enforce ownership and role permissions; prevent unauthorized users from retrieving another user's case, evidence or report.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `backend/app/security/demo.py`; `backend/app/api/routes/lab.py`; `backend/app/core/config.py`; `backend/app/core/throttle.py` |
| Supporting database models | `backend/app/database/models/user.py`; `audit_log.py`; `consent.py`; `backend/app/database/repositories/analysis_repository.py` |
| Android session / network code | `android/app/src/main/java/com/trustpay/sentinel/Lab.java`; `network/ApiClient.java`; `network/ConnectionManager.java`; `network/RequestGate.java` |
| Relevant backend tests | `backend/tests/test_e2e.py`; `backend/tests/test_lab.py`; `backend/tests/test_session_lifecycle.py`; `backend/tests/test_session_manager.py`; `backend/tests/test_request_context.py`; `backend/tests/test_analysis.py` |
| Relevant Android tests | `android/app/src/test/java/com/trustpay/sentinel/network/ApiTest.java`; `RecoveryTest.java`; `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` |
| Screenshots | `screenshots/R4.jpeg`; `screenshots/Profile.jpg` |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | Technical report p. 10 describes owner, other-user, analyst and administrator boundaries, session expiry/revocation, password protection, encrypted evidence and denial of unauthorized access. p. 12 reports 100/100 R4 checks passed within the stated test scope. |
| Limitation to disclose | These are prototype/development tests, not an independent production security audit. Do not expose demo credentials, keys, tokens or real personal/payment data in screenshots or video. |

### R5 — Multilingual accessibility and user guidance

**Requirement summary:** Provide language selection and localized safety guidance, maintain usability across layouts and support spoken warnings/onboarding where the device voice is available.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `android/app/src/main/java/com/trustpay/sentinel/LocaleManager.java`; `MainActivity.java`; `Labels.java` |
| Localized resources | `android/app/src/main/res/values/strings.xml`; `values-te/strings.xml`; `values-hi/strings.xml`; `values-ta/strings.xml`; `values-kn/strings.xml`; `values-mr/strings.xml` |
| Android instrumentation | `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` (locales and r5 modes) |
| Android JVM tests | `android/app/src/test/java/com/trustpay/sentinel/CorrectionTest.java`; `LocalInputTest.java` |
| Screenshots | `screenshots/R5.jpeg`; `screenshots/Languages.jpg`; `screenshots/Hindi.jpg`; `screenshots/telugu.jpg`; `screenshots/Tamil.jpg` |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | Technical report pp. 7, 9 and 15 discusses English/Telugu captures, six UI languages and a 360 dp layout run. p. 12 reports 100/100 R5 checks passed within the defined scope. |
| Limitation to disclose | The README states that backend analysis accepts English, Telugu and Hindi; Tamil, Kannada and Marathi are interface options only. The report says the official web accessibility requirement remains open. Speech depends on an installed compatible voice pack; physical-device accessibility validation remains needed. |

### NFR — Reliability, performance, compatibility and operational behavior

**Requirement summary:** Demonstrate stable backend behavior, input validation, concurrency handling, failure recovery, Android compatibility and measured latency under the documented test conditions.

| Evidence type | Mapping |
|---|---|
| Primary implementation | `backend/app/core/throttle.py`; `backend/app/core/exceptions.py`; `backend/app/core/exception_handlers.py`; `backend/app/database/session.py`; `backend/app/database/readiness.py`; `backend/app/services/session_lifecycle.py` |
| NFR / validation tests | `backend/tests/test_nfr.py`; `backend/tests/test_concurrent_sessions.py`; `backend/tests/test_cancellation.py`; `backend/tests/test_execution_deadlines.py`; `backend/tests/test_transaction_recovery.py`; `backend/tests/run_validation.py` |
| Android build / instrumentation | `android/app/build.gradle`; `android/gradlew`; `android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java` |
| Result artifacts | `R5_NFR_RESULTS.md`; `VALIDATION_RESULTS.json`; `acceptance.json`; `backend/tests/fixtures/validation_cases.json` |
| Screenshots | `screenshots/Dashboard.jpg`; `screenshots/Analysis.jpg`; `screenshots/History.jpg`; `screenshots/R1.jpeg`–`R5.jpeg` where the visible screen supports the relevant behavior |
| Demo video time | See actual timestamp range in Section 6 |
| Reported evaluation | README / technical report report 413 backend regression/NFR tests passed with one warning, 44 Android JVM tests passed, 2,020/2,500 scheduled scenarios passed, 232 failed and 248 unknown. Backend p95 is reported as 150.35 ms for 100 in-process requests; a single connected Android observation is 1,779 ms and cannot establish device p95. |
| Limitation to disclose | Docker runtime and physical-device performance are documented as unverified. The 2,500-case result includes unknowns and failures; do not describe all scenarios as passed. |

## 4. Feature-level screenshot index

The following image files exist in the supplied screenshot ZIP. This index is a filename-to-topic association based on the filenames and the project/report context; when preparing the final submission, ensure each image visibly demonstrates the named feature.

| Screenshot file | Intended evidence area |
|---|---|
| `screenshots/R1.jpeg` | R1 payment analysis |
| `screenshots/R2.jpeg` | R2 scam journey |
| `screenshots/R3.jpeg` | R3 evidence/report |
| `screenshots/R4.jpeg` | R4 security/access |
| `screenshots/R5.jpeg` | R5 language/accessibility |
| `screenshots/Analysis.jpg` | Analysis workflow |
| `screenshots/Inputs.jpg` | Payment input fields |
| `screenshots/risk score.jpg` | Risk score/result |
| `screenshots/Risk Scoring.png` | Risk scoring |
| `screenshots/User Intent.png` | Declared intent |
| `screenshots/Payment Verification.png` | Payment verification |
| `screenshots/Intelligent Pattern Fraud Detection.png` | Pattern/fraud detection |
| `screenshots/Known Patterns.png` | Known-pattern detection |
| `screenshots/Scam Message Detection.png` | Scam-message detection |
| `screenshots/Unfamiliar Behaviour.png` | Familiarity/behavior analysis |
| `screenshots/Receipient Classification.png` | Recipient classification (filename spelling preserved) |
| `screenshots/Merchant Identify matching.png` | Merchant identity matching |
| `screenshots/Unusual Activities.png` | Activity anomaly |
| `screenshots/Suspicious Activity.png` | Suspicious activity |
| `screenshots/Fraud Classification.png` | Fraud classification |
| `screenshots/Proof Of Purpose.png` | Proof-of-purpose evidence |
| `screenshots/Analysis History.png` | Analysis history |
| `screenshots/History.jpg` | History view |
| `screenshots/Dashboard.jpg` | Dashboard |
| `screenshots/Profile.jpg` | Profile/role selection |
| `screenshots/Languages.jpg` | Language selection |
| `screenshots/Hindi.jpg` | Hindi interface |
| `screenshots/telugu.jpg` | Telugu interface |
| `screenshots/Tamil.jpg` | Tamil interface |

## 5. AI / ML and algorithm-to-code mapping

| Model / method | Code file(s) | Related tests / evidence |
|---|---|---|
| Model initialization and training | `backend/app/detection_models/training.py` | `backend/tests/test_detection.py`; model demo command in README |
| Detection orchestration | `backend/app/detection_models/runner.py` | `backend/tests/test_detection.py`; `test_feature_validation.py` |
| Text / intent classifiers | `backend/app/detection_models/classifiers.py` | `backend/tests/test_detection.py`; `backend/tests/test_feature_validation.py` |
| Anomaly detection | `backend/app/detection_models/anomalies.py` | `backend/tests/test_detection.py`; `backend/tests/test_feature_validation.py` |
| Recipient familiarity | `backend/app/detection_models/familiarity.py` | `backend/tests/test_detection.py`; `backend/tests/test_feature_validation.py` |
| Combined contextual risk score | `backend/app/detection_models/context_score.py` | `backend/tests/test_detection.py`; `backend/tests/test_feature_validation.py` |
| Feature extraction / history | `backend/app/processing/extract.py`; `history.py`; `pipeline.py` | `backend/tests/test_processing.py`; `backend/tests/test_analysis.py` |
| Journey graph and sequence correlation | `backend/app/services/journey.py` | `backend/tests/test_lab.py`; `backend/tests/test_e2e.py` |
| Evidence cryptographic handling | `backend/app/api/routes/lab.py`; `backend/app/contracts/evidence.py` | `backend/tests/test_lab.py`; `backend/tests/test_e2e.py` |

**Run the model demonstration** from the repository root after installing `backend/requirements.txt`:

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -X utf8 -m app.detection_models.demo
Pop-Location
```

Linux/macOS equivalent:

```bash
(cd backend && .venv/bin/python -X utf8 -m app.detection_models.demo)
```

The README states that the model training module fits/caches prototype estimators in memory. `metrics.json` and `acceptance.json` are evaluation artifacts, not serialized model-weight files. The report explicitly says a trained graph neural network has not been implemented or tested.

## 6. Demo video timestamp mapping

**Video reviewed:** `Demo video .mp4` — duration 05:00. Times below are elapsed video times, in `mm:ss`. They identify the start/end of the relevant narrated/demo segment; they do not independently prove backend behavior or a successful test.

| Requirement / feature | Video start | Video end | What is shown |
|---|---:|---:|---|
| Introduction / product scope | 00:00 | 00:15 | TrustPay product overview and “think before you pay” purpose. |
| R1 — Payment link/request analysis | 00:15 | 00:35 | Payment-link analysis flow and suspicious UPI handle verification. |
| R1 — QR/code input | 00:55 | 01:10 | QR/code scan and decoded-field review. |
| R1 — Risk result and warning | 01:10 | 01:25 | Example payment review shows 30/100, Medium, displayed 4 ms, and a warning. |
| R1 — Multi-channel / document inputs | 01:25 | 02:15 | SMS/chat evidence, document/receipt input, URL and voice/transcript examples. |
| R1 — Payment direction verification | 02:15 | 02:30 | Mathematical output slide for payment-direction verification. |
| R2 — Scam journey | 02:30 | 02:45 | Separate scam-journey example and critical alert. |
| R2 — Graph / fraud-ring and pattern detection | 02:45 | 03:20 | High-risk fraud-ring slide, graph clustering / NetworkX and pattern-detection visuals. |
| R2 — Unusual recipient/account activity | 03:10 | 03:20 | Mathematical output for unusual account activity. |
| R3 — Incident workflow | 03:20 | 03:35 | Open a flagged case and show the incident workflow. |
| R3 — Evidence and history | 03:35 | 03:50 | SHA-256 report and case-history segment. |
| R4 — Local role profiles | 03:50 | 04:20 | User/analyst/admin local profiles and profile switching. |
| R5 — Accessibility / voice warnings | 04:20 | 04:35 | Simple mode, voice warnings and language settings. |
| R5 — Multilingual alerts | 04:35 | 04:50 | Telugu, Hindi and Tamil alert screens. |
| Closing / team / test-case mention | 04:50 | 05:00 | Team identification and test-case closing slide. |

### Video evidence limitations

- The video is a narrated product demonstration with UI captures and explanatory slides. It is not a substitute for raw automated test logs, a reproducible 50+50 journey evaluation, a security penetration-test report or a performance benchmark.
- The 4 ms value is shown for one example result in the demo; it must not be represented as p95 latency or a load-test result.
- The role-profile segment demonstrates local profile views. The report notes that server-side role enforcement is not established by local profile selection alone.
- The R3 segment shows an evidence/report workflow and SHA-256/case-history presentation. The report still requires separate confirmation that a PDF can be exported, saved and reopened.
- The R2 slides show graph/fraud-ring concepts and outputs, but the reported graph discovery result and journey-level evaluation limitations remain as documented in Section 8.
- Video times above are approximate segment boundaries based on sampled frames and on-screen section titles. For a final submission where second-level precision is important, use the timestamps as navigation points and verify the exact frame boundary in a video player.

## 7. Reproduction commands for reviewers

The README and technical report specify Python 3.12, JDK 21 and Android SDK 35 for the protected demonstration.

### Backend setup and launch (Windows PowerShell)

```powershell
py -3.12 -m venv backend\.venv
$py = ".\backend\.venv\Scripts\python.exe"
& $py -m pip install -r backend\requirements.txt
.\backend\demo.ps1
```

In a second terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/ready
```

### Android build and connection

```powershell
cd android
.\gradlew.bat :app:assembleDebug :app:testDebugUnitTest
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb reverse tcp:8000 tcp:8000
```

### Backend regression tests and validation

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/test_feature_validation.py --ignore=tests/test_e2e.py
.\.venv\Scripts\python.exe -m tests.run_validation
```

The full validation command rewrites evaluation reports. Run it in a disposable checkout if the submitted result files must be preserved. Android instrumentation evidence is required for the R5 rows in the validation output.

## 8. Known gaps and claims that must remain qualified

1. **Video timestamps:** missing because the demo video has not been uploaded.
2. **R1 precision:** reported 79.37%, below the 85% target; disclose this clearly.
3. **Graph discovery:** report records 20/50 expected positives, so graph recall needs improvement.
4. **R3 export:** PDF preview/rendering is evidenced, but saved-file export and reopening need separate confirmation.
5. **R5 scope:** six interface languages are available, but backend analysis supports only English, Telugu and Hindi. Official web accessibility is still open.
6. **NFR:** Docker runtime and physical-device performance are unverified; one Android timing sample cannot establish p95.
7. **Security:** test evidence does not equal a production security audit.
8. **AI model claims:** do not claim a trained GNN or a live UPI fraud model. The report describes synthetic-data prototype estimators and rule/hybrid/graph components.
9. **Screenshot interpretation:** filenames alone do not prove the feature passed. Ensure each image is legible and visibly shows the claimed screen/state.
10. **Test results:** figures in this document are reported in the supplied README/technical report. They have not been independently rerun while creating this mapping.

## 9. Final submission checklist

- [x] Technical report received and reviewed.
- [x] README received and reviewed.
- [x] Source-code ZIP received and archive paths inspected.
- [x] GitHub repository link received.
- [x] Screenshot ZIP received and 29 image filenames indexed.
- [x] Final demo video uploaded and reviewed.
- [x] Requirement-level video timestamp map added (approximate segment boundaries).
- [ ] Confirm each screenshot visibly matches its mapped requirement.
- [ ] Re-run the documented test commands on the exact final commit and retain raw logs.
- [ ] Record the final commit hash in this document.
- [ ] Confirm whether the PDF report export can be saved and reopened from Android.
- [ ] Remove any secrets, access tokens, real UPI IDs, personal information or private credentials from all submitted evidence.

---

**Evidence mapping prepared from the supplied project documentation, README, source ZIP and screenshot ZIP.** Update this file if the final code commit, screenshots or demo video changes.
