"""Run from backend with python -m tests.run_validation. Collect failures without stopping."""
import hashlib,json,os,platform,re,sys,tempfile,time,statistics,math
from pathlib import Path
from collections import Counter
from .test_feature_validation import predict,frozen,PATH,KEYS
from .test_e2e import sandbox
from .test_nfr import load

ROOT=PATH.parents[3]
OUT=ROOT/"VALIDATION_RESULTS.json"
CLOCK=time.perf_counter_ns


def execute():
    cases=frozen()
    assert len(set(c["id"] for c in cases))==len(cases)==2500
    for k in KEYS:
        assert sorted(Counter(c["label"] for c in cases if c["key"]==k).values())==[50,50]
    data=dict(dataset=hashlib.sha256(PATH.read_bytes()).hexdigest(),
        environment=dict(os=platform.platform(),python=sys.version.split()[0],cpu=platform.processor(),
            threads=os.cpu_count(),mode="ASGI TestClient, SQLite, serial except explicit load; emulator R5",epoch=time.time()),
        cases=[],load=[])
    wall=CLOCK()
    cpu=time.process_time()
    with tempfile.TemporaryDirectory() as tmp,sandbox(tmp) as fresh:
        start=CLOCK()
        with fresh() as lab:
            data["startup_ms"]=(CLOCK()-start)/1e6
            lab.login()
            lab.call("analyze",dict(sample="friend"))
            data["cold_payment_ms"]=lab.times[-1]["ms"]
        for n in (1,5,10):
            data["load"].append(load(fresh,n))
        for key in ["integrated","R3","R4"]+KEYS[:21]:
            for c in (x for x in cases if x["key"]==key):
                start=CLOCK()
                row={k:c[k] for k in ("id","feature","key","label","expected","language","rule")}
                row.update(error=None,actual={},prediction=None,status="FAIL",environment="host")
                try:
                    if key in ("integrated","R3","R4"):
                        with fresh() as lab:
                            row.update(actual=lab.actual,requests=lab.times)
                            lab.check(c)
                            pred=lab.actual.get("prediction") if key=="integrated" else True
                            if key!="integrated":lab.actual["completed"]=True
                    else:
                        pred,row["actual"]=predict(c)
                    row["prediction"]=pred
                    if pred is None:
                        row.update(status="UNKNOWN",error="Insufficient evidence or abstention")
                    elif pred==(True if key in ("R3","R4") else c["expected"]):row["status"]="PASS"
                    else:row["error"]="Expected outcome differs"
                except Exception as exc:
                    row["error"]=type(exc).__name__+(": "+str(exc)[:120] if isinstance(exc,AssertionError) else "")
                    row["prediction"]=row["actual"].get("prediction")
                row["latency_ms"]=(CLOCK()-start)/1e6
                data["cases"].append(row)
            print(key,Counter(r["status"] for r in data["cases"] if r["key"]==key),flush=True)
            OUT.write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
    elapsed=(CLOCK()-wall)/1e9
    data["environment"].update(wall_seconds=elapsed,cpu_one_core_pct=100*(time.process_time()-cpu)/elapsed)
    if os.name=="nt":
        import ctypes
        counters=(ctypes.c_size_t*12)()
        try:
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(counters),ctypes.sizeof(counters)):
                data["environment"]["peak_working_set_bytes"]=counters[1]
        except OSError:
            data["environment"]["peak_working_set_bytes"]=None
    return data


def ui(data):
    data["cases"]=[r for r in data["cases"] if r["key"]!="R5"]
    log=ROOT.parent/"r5.log"
    results={int(i):(s,float(t)) for i,s,t in re.findall(r"r5_(\d+)=(PASS|FAIL),([\d.]+)",log.read_text(encoding="utf8") if log.exists() else "")}
    for c in frozen()[-100:]:
        status,ms=results.get(c["payload"]["index"],("BLOCKED",None))
        data["cases"].append(dict(id=c["id"],feature="R5",key="R5",language=c["language"],label=c["label"],
            expected=c["expected"],actual=dict(check=c["description"],result=status),status=status,latency_ms=ms,
            error=None if status=="PASS" else "Android check failed or unavailable",environment="emulator-5554"))
    OUT.write_text(json.dumps(data,indent=1,ensure_ascii=False),encoding="utf8")


def stats(values):
    values=sorted(values)
    if not values:return {}
    return dict(n=len(values),minimum=values[0],mean=statistics.mean(values),median=statistics.median(values),
        p95=values[math.ceil(.95*len(values))-1],p99=values[math.ceil(.99*len(values))-1],maximum=values[-1])


def ratio(a,b):
    return a/b if b else None


def score(rows):
    counts=Counter(r["status"] for r in rows)
    out={s:counts[s] for s in ("PASS","FAIL","UNKNOWN","BLOCKED")}
    out["latency"]=stats([r["latency_ms"] for r in rows if r["latency_ms"] is not None])
    out["adjusted_accuracy"]=counts["PASS"]/len(rows)
    out["coverage"]=sum(r.get("prediction") is not None for r in rows)/len(rows)
    out["status"]="PASS" if counts["PASS"]==len(rows) else "FAIL" if counts["FAIL"] else "PARTIAL"
    if rows[0]["key"] in ("R3","R4","R5"):
        out["coverage"]=1-counts["BLOCKED"]/len(rows)
    if isinstance(rows[0]["expected"],bool):
        pairs=Counter((r["expected"],r["prediction"]) for r in rows if r["prediction"] is not None)
        tp,fp,tn,fn=[pairs[x] for x in [(True,True),(False,True),(False,False),(True,False)]]
        out.update(tp=tp,fp=fp,tn=tn,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),
            f1=ratio(2*tp,2*tp+fp+fn),specificity=ratio(tn,tn+fp),fpr=ratio(fp,tn+fp),
            fnr=ratio(fn,tp+fn),accuracy=ratio(tp+tn,tp+tn+fp+fn))
    return out


def pct(value):
    return "—" if value is None else f"{100*value:.2f}%"


def report(data):
    rows=data["cases"]
    assert len(rows)==2500 and len({r["id"] for r in rows})==2500
    assert hashlib.sha256(PATH.read_bytes()).hexdigest()==data["dataset"]
    data["release"]="HOLD"
    data["docker"]="BLOCKED"
    groups={key:[r for r in rows if r["key"]==key] for key in KEYS}
    metrics=data["metrics"]={k:score(g) for k,g in groups.items()}
    overall=metrics["integrated"]
    counts=data["totals"]={s:sum(r["status"]==s for r in rows) for s in ("PASS","FAIL","UNKNOWN","BLOCKED")}
    workflows=sum(bool(r["actual"].get("workflow")) for r in groups["integrated"])
    data["workflow_completions"]=workflows
    perf=data["timing"]={}
    for key,op in [("integrated","analyze"),("R3","verify"),("R3","reports")]:
        req=[x for r in groups[key] for x in r.get("requests",[]) if x["op"]==op]
        perf[op]=dict(stats([x["ms"] for x in req]),timeouts=sum(x["http"] in (408,504) for x in req),
                      errors=sum(x["http"]>=400 for x in req))
    # The initial trace grouped requests by first path element. In a successful
    # draft path the report POST immediately precedes the first PDF retrieval.
    generation=[]
    for row in groups["R3"]:
        req=row.get("requests",[])
        for before,after in zip(req,req[1:]):
            if before["op"] in ("cases","generate_pdf") and after["op"]=="reports" and after["http"]==200:
                generation.append(before["ms"])
                break
    perf["PDF generation"]=stats(generation)
    perf["journey"]=stats([r["latency_ms"] for r in groups["journey"]])
    perf["inference"]=stats([r["latency_ms"] for r in rows if r["key"] in KEYS[:20]])
    for run in data["load"]:
        batch=run["requests"]
        perf[str(run["clients"])+" clients"]=dict(stats([r["ms"] for r in batch]),errors=sum(not r["ok"] for r in batch),
            timeouts=sum(r["http"] in (408,504) for r in batch),throughput=run["throughput"])
    def read(name):
        f=ROOT.parent/name
        return f.read_text(encoding="utf8",errors="replace") if f.exists() else ""
    for key,log,marker in [("Android payment","emulator.log","friendMs"),("Offline engine","offline-final.log","offlineMs")]:
        perf[key]=stats([float(v) for v in re.findall(marker+r"=([\d.]+)",read(log))])
    data["android"]={name:re.findall(r"result=((?:PASS|FAIL)[^\r\n]*)",read(name)) for name in
        ["offline-final.log","timeout.log","locales.log","locales-small.log","emulator.log"]}
    env=data["environment"]
    lines=["# TrustPay Sentinel AI • Release validation","",
        "**Release on hold.** Synthetic evaluation only. No payments, production identity, bank queries or external filings.",
        "",f"Scheduled 2,500 · executed {2500-counts['BLOCKED']:,} · passed {counts['PASS']:,} · failed {counts['FAIL']:,} · unknown {counts['UNKNOWN']:,} · blocked {counts['BLOCKED']:,}.",
        f"Successful scenarios across the entire schedule {counts['PASS']/2500:.2%}. Functional checks are excluded from fraud metrics.",
        "", "## Integrated decision quality",
        f"{workflows}/100 API workflows completed. High or critical (score above 50) is the preselected positive decision. The 50 scam and 50 normal inputs use independent synthetic payment notes.",
        f"TP {overall['tp']} · FP {overall['fp']} · TN {overall['tn']} · FN {overall['fn']}. Precision {pct(overall['precision'])} against ≥85%. Recall {pct(overall['recall'])}, F1 {pct(overall['f1'])}, accuracy {pct(overall['accuracy'])}, coverage {pct(overall['coverage'])}.",
        f"Payment request p95 {perf['analyze']['p95']:.2f} ms against <1,500 ms in process. Device transport requires a separate benchmark.",
        "", "## Feature scorecard",
        "Each row has 50 SCAM and 50 NORMAL cases. Indicator metrics use independent feature targets. Intent uses exact multiclass matches. Absent metrics are undefined. Adjusted accuracy divides correct outcomes by all 100 cases. The final row evaluates end-to-end decisions.",
        "", "|Feature|TP/FP/TN/FN|Precision|Recall|F1|Accuracy|Specificity|FPR|FNR|Coverage|Adjusted|Unknown|Blocked|Mean ms|p95 ms|Status|",
        "|---|"+"---:|"*15]
    for k in KEYS[:22]:
        m=metrics[k]
        matrix="/".join(str(m[x]) for x in ("tp","fp","tn","fn")) if "tp" in m else "—"
        rates="|".join(pct(m.get(x)) for x in ("precision","recall","f1","accuracy","specificity","fpr","fnr","coverage","adjusted_accuracy"))
        lines.append(f"|{k} {groups[k][0]['feature']}|{matrix}|{rates}|{m['UNKNOWN']}|{m['BLOCKED']}|{m['latency']['mean']:.2f}|{m['latency']['p95']:.2f}|{m['status']}|")
    lines+=["","Intent is exact class agreement. Familiarity measures unfamiliar recipients. Journey measures linked warnings within the temporal window. Fraud uses FRAUD versus LEGIT. Other indicator models use a score of at least 60. REVIEW, missing evidence, cluster noise and ambiguous output abstain. Model scores are uncalibrated. The integrated row reports full workflow duration, including sign-in and evidence checks.",
        "","## Timing","Milliseconds, nearest-rank percentiles. Concurrent batches each submit one request per client. CPU measures process time relative to one core. Error counts include deliberate adverse responses. No latency trimming. A single device observation cannot establish a percentile.",
        "","|Scope|N|Min|Mean|Median|p95|p99|Max|Timeouts|Errors|Requests/s|","|---|"+"---:|"*10]
    for k,v in perf.items():
        if not v:continue
        numbers="|".join("—" if v["n"]==1 and x in ("p95","p99") else f"{v[x]:.2f}" for x in ("minimum","mean","median","p95","p99","maximum"))
        lines.append(f"|{k}|{v['n']}|{numbers}|{v.get('timeouts','—')}|{v.get('errors','—')}|{v.get('throughput',1000/v['mean'] if v['mean'] else 0):.2f}|")
    lines+=[f"","First app initialization after imports and seed preparation took %.2f ms. First payment took %.2f ms."%(data["startup_ms"],data["cold_payment_ms"]),
        "Analyze includes ASGI request parsing, extraction, applicable engines, risk, persistence and response serialization. Inference includes preparation. Journey measures correlation in memory. Reports measures PDF retrieval. Rates outside concurrent batches are reciprocal mean service times.",
        "",str(env),"",f"Fixture SHA-256 `{data['dataset']}`.",
        "","## Functional checks","Each group contains 50 valid and 50 adverse cases."]
    for k in ("R3","R4","R5"):
        m=metrics[k]
        lines.append(f"- {k} • {m['PASS']} pass, {m['FAIL']} fail, {m['BLOCKED']} blocked.")
    lines+=["","## Android and regression evidence","",
        "The baseline passed 406 backend tests. After the SQLite correction, 413 passed including three load checks, production lab exclusion and three unsupported-language rejections with one Starlette deprecation warning. Android debug and test APKs built using JDK 21. All 44 JVM tests passed. Installed on emulator-5554, Android API 35. The protected UI exercised a weekly payment and a separate refund sequence, switched languages, verified evidence, rendered a PDF and logged out. The normal UI flow checked arrival at the evidence screen. Authorization assertions are API-level. No physical phone was attached.",
        "","|Device trace|Observed result|","|---|---|"]
    for name,values in data["android"].items():
        if name=="emulator.log": values=[v for v in values if "lab" in v]
        lines.append("|"+name+"|"+(", ".join(values) or "Unavailable")+"|")
    lines+=["","The 360 dp emulator run checks navigation and language persistence at phone width. It does not certify the official web layout. PDF generation uses the successful report request immediately preceding PDF retrieval. The first offline assertion was corrected separately.","","## Failed scenario IDs"]
    for k,g in groups.items():
        failed=[r["id"] for r in g if r["status"]=="FAIL"]
        if failed:lines.append("- "+k+" • "+", ".join(failed))
    lines+=["","Unknown and blocked records, actual results, timing and errors are indexed by case ID in VALIDATION_RESULTS.json.",
            "",NOTES]
    (ROOT/"R5_NFR_RESULTS.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding="utf8")

NOTES = r"""## Scope and acceptance gaps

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
"""

if __name__=="__main__":
    data=json.loads(OUT.read_text(encoding="utf8")) if "--report" in sys.argv else execute()
    if "--report" not in sys.argv or not any(r["key"]=="R5" for r in data["cases"]):
        ui(data)
    report(data)
