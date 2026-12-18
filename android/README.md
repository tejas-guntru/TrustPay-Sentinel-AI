# TrustPay Sentinel AI — Native Android scaffold

This is a native Java Android app using Android SDK widgets. It does **not** embed or depend on the earlier React website. It is designed for Android 7.0+ (API 24) and compiled with Android SDK 35. Target SDK 34 is used for the local prototype; production publication requirements must be reviewed separately.

## Run in Android Studio

1. Open Android Studio and choose **Open**.
2. Select the `android` directory (not the repository root).
3. Use the bundled JDK 21, select SDK 35 and allow Gradle sync.
4. Connect a test phone with USB debugging, or run an Android emulator.
5. Press **Run**. The Android Studio build is separate from the manually compiled and signed preview APK; if Android reports a mismatched signature, uninstall the preview first (this clears its local demo data) and then install the Studio build.

From PowerShell at this directory, an alternative build command is `.\gradlew.bat assembleDebug`. Android Studio generates `local.properties` pointing at your SDK; do not commit it.

The preview APK was compiled directly with SDK `aapt2`, `javac`, D8, zipalign and apksigner; package and signatures verified. Gradle's daemon connection and ADB server were blocked in the execution environment, so Gradle sync, device installation and runtime UI verification remain pending. The preview signature is for local testing only and is not a production signing key.

## Working native demo

- Home dashboard with module shortcuts and local analysis counts.
- Native Analyze form. Load a fictional refund scam and analyze it using offline starter rules. The result includes the score, matched rules and missing evidence.
- Native analysis history stored on the device; clear it from Settings.
- Simulated independent verification and cancellation; no payment moves.
- Local complaint draft with clipboard copy; no real report submission.
- English, Telugu and Hindi warning text, Android TTS voice attempt, and replayable four-step onboarding.
- A local-only FastAPI connection option for the existing backend.

## Optional FastAPI backend

The APK works offline by default. To test the existing repository backend on an Android Studio emulator, start it in PowerShell:

```powershell
cd ..\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In app Settings enable local API mode and select **Android emulator (10.0.2.2)**. With a USB-debugging phone use `adb reverse tcp:8000 tcp:8000` and select **USB adb reverse**. Errors are displayed rather than silently falling back to offline scoring. API input is synthetic only. Cleartext HTTP is allowed for local development only; production must enforce secure transport and server authorization.

## Placeholders for team members

| Owner | Native screen / module | Remaining work |
|---|---|---|
| Frontend | Android views | Improve accessible interaction, test device layouts, complete graphic/UI polish |
| Backend | Local FastAPI mode | Authenticated API integration and database models |
| R1 | Analyze + assessment | QR scanner, history, validated feature fusion and calibration |
| R2 | Journey intelligence | Computed graph, escalation logic and held-out evaluation |
| R3/R4 | Evidence, community, investigator, admin, registration | Actual PDF, integrity manifest, moderation, JWT, RBAC, audit and rate limits |
| R5/NFR | Settings, warning voice, onboarding | Full translations and audio fallback, device and performance tests |

**No real accounts, bank integrations, real payment transfers, fraud probability estimates or verified government integrations.** Use only fictional requests and do not put actual account/OTP/PIN data into this app.
