# TrustPay Android redesign verification

The local develop branch is at 169245a. Its merge stopped at the earlier Phase 3 snapshot. The working tree includes the R1–R4 sources from 1d1b4e7, plus the redesigned Android UI and additive journey edge and familiarity fields. No branches or index entries changed. The pre-existing sample incident PDF was left untouched.

## Android 15 emulator
- Six-language instrumentation returned PASS locales width=320 and PASS locales width=430. Direct locale changes checked the saved preference and an unsaved sample identifier. Screen checks exercised Home, Analyze, voice input, Settings, History and sign-in. Offline risk was exercised in English and Hindi.
- PASS lab on the 430dp emulator with an ephemeral SQLite database. The signed-in test entered four refund events, switched to Telugu and back on the same incident, called verification and generated and rendered the PDF. The first attempt stalled on the test password pipe. A blocking write to the private FIFO resolved it. No credentials are included.
- Backend pytest returned 406 passed with one Starlette deprecation warning. Android JVM XML reported 40 tests, zero failed, skipped or errored. Gradle testDebugUnitTest, assembleDebug and assembleDebugAndroidTest succeeded. apksigner verified v2.
- Screenshots under d360 are 320dp and d268 are 430dp. The original screenshot was captured from the existing R1–R4 APK at 384dp. These are emulator captures with synthetic data.
- See HACKATHON.md in the repository root for protected demo startup. Use the top bar language control or Settings. Simple mode increases type and touch sizes. Offline checks use local rules. The development workspace uses the authenticated service through USB reverse forwarding.

## Localization coverage
The default English, Telugu, Hindi, Tamil, Kannada and Marathi strings.xml files have the same 269 nonempty resource keys each. Labels.java lists these identifiers. LocaleManager refreshes bound controls in place. The counts measure key parity only. Original evidence, IDs and hashes stay unchanged. Some technical output, model prose, errors, report content and legacy screens remain in English. The English lookup fallback means full localization is incomplete. Registration has no live service. Old placeholder pages are excluded from primary navigation.

Model input is separate from the display locale. English, Telugu and Hindi are supported by the existing input contract. Tamil and Kannada script checks cover manual text and voice/message paths. Marathi shares a script with Hindi, so automatic differentiation is not provided. Speech playback checks the selected language and directs users to Android settings on failure. Regional audio availability, TalkBack, physical phones, exhaustive glyph coverage, restart persistence, analyst/admin UI in all locales, document export and large-scale accessibility were not independently validated. The language tests invoke the same locale handler as the selector. They do not exercise every dialog or control.

## Build and review
From android with JDK 21 and the Android SDK run gradlew.bat testDebugUnitTest assembleDebug assembleDebugAndroidTest. The local integration harness uses mode locales or lab. The lab test requires a disposable environment with a private cache/lab-login named pipe supplied through a blocking writer. Do not use real credentials or financial information. The APK is a debug build.

## Working tree inventory

~~~text
 M android/app/src/androidTest/java/com/trustpay/sentinel/IntegrationChecks.java
 M android/app/src/main/java/com/trustpay/sentinel/InputForms.java
 M android/app/src/main/java/com/trustpay/sentinel/MainActivity.java
 M android/app/src/main/java/com/trustpay/sentinel/ReviewScreen.java
 M android/app/src/main/res/values/styles.xml
 M backend/app/database/models/analysis_session.py
 M backend/app/database/models/evidence.py
 M backend/app/database/models/fraud_report.py
 M backend/app/database/models/user.py
 M backend/app/detection_models/classifiers.py
 M backend/app/detection_models/familiarity.py
 M backend/app/detection_models/runner.py
 M backend/app/main.py
 M backend/requirements.txt
 M backend/tests/evaluate_workbook.py
 M backend/tests/test_migrations.py
?? HACKATHON.md
?? android/REDESIGN.md
?? android/app/src/main/java/com/trustpay/sentinel/Lab.java
?? android/app/src/main/java/com/trustpay/sentinel/Labels.java
?? android/app/src/main/java/com/trustpay/sentinel/LocaleManager.java
?? android/app/src/main/java/com/trustpay/sentinel/Studio.java
?? android/app/src/main/res/values-hi/strings.xml
?? android/app/src/main/res/values-kn/strings.xml
?? android/app/src/main/res/values-mr/strings.xml
?? android/app/src/main/res/values-ta/strings.xml
?? android/app/src/main/res/values-te/strings.xml
?? android/app/src/main/res/values/strings.xml
?? android/screenshots/before.png
?? android/screenshots/d268/assessment-hi.png
?? android/screenshots/d268/assessment.png
?? android/screenshots/d268/home-en.png
?? android/screenshots/d268/home-hi.png
?? android/screenshots/d268/home-kn.png
?? android/screenshots/d268/home-mr.png
?? android/screenshots/d268/home-ta.png
?? android/screenshots/d268/home-te.png
?? android/screenshots/d268/journey-te.png
?? android/screenshots/d268/journey.png
?? android/screenshots/d268/payment-te.png
?? android/screenshots/d268/report-preview.png
?? android/screenshots/d268/signin-ta.png
?? android/screenshots/d268/vault.png
?? android/screenshots/d360/assessment-hi.png
?? android/screenshots/d360/assessment.png
?? android/screenshots/d360/home-en.png
?? android/screenshots/d360/home-hi.png
?? android/screenshots/d360/home-kn.png
?? android/screenshots/d360/home-mr.png
?? android/screenshots/d360/home-ta.png
?? android/screenshots/d360/home-te.png
?? android/screenshots/d360/payment-te.png
?? android/screenshots/d360/signin-ta.png
?? backend/alembic/versions/0003_incidents.py
?? backend/app/api/routes/lab.py
?? backend/app/detection_models/context_score.py
?? backend/app/security/demo.py
?? backend/app/services/journey.py
?? backend/demo.ps1
?? backend/sample-incident.pdf
?? backend/tests/test_lab.py
~~~
