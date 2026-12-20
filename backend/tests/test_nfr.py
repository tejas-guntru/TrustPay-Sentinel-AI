from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter_ns

import pytest
from .test_e2e import lab_factory


def load(factory,n):
    with factory() as lab:
        lab.login()
        gate=Barrier(n,timeout=30)
        def one(i):
            gate.wait()
            start=perf_counter_ns()
            status=0
            try:
                r=lab.c.post("analyze",json=dict(sample=["friend","refund","hospital","spike","direction"][i%5]))
                status=r.status_code
                ok=status==200 and len(r.json()["outputs"])==20
            except Exception:
                ok=False
            return dict(ms=(perf_counter_ns()-start)/1e6,http=status,ok=ok)
        with ThreadPoolExecutor(n) as pool:
            start=perf_counter_ns()
            rows=list(pool.map(one,range(n)))
            return dict(clients=n,requests=rows,throughput=n*1e9/(perf_counter_ns()-start))


@pytest.mark.parametrize("clients",[1,5,10])
def test_load(lab_factory,clients):
    assert all(r["ok"] for r in load(lab_factory,clients)["requests"])

def emulator(serial):
    """Local loopback only. Send a single ephemeral password using the test APK FIFO."""
    import os,subprocess,socket,tempfile,time,threading
    from pathlib import Path
    import uvicorn
    from .test_e2e import sandbox

    adb=[str(Path(os.environ["ANDROID_HOME"])/"platform-tools/adb.exe"),"-s",serial]
    pkg="com.trustpay.sentinel"
    def command(*args,**kw):
        return subprocess.run(adb+list(args),check=True,capture_output=True,timeout=180,**kw).stdout.decode()
    def instrument(mode,origin):
        t=time.monotonic()
        output=command("shell","am","instrument","-w","-e","mode",mode,"-e","origin",origin,
                       pkg+".test/"+pkg+".IntegrationChecks")
        print(output.strip(),round(time.monotonic()-t,2),flush=True)
        return output
    instrument("offline","http://127.0.0.1:38974")
    with tempfile.TemporaryDirectory() as root,sandbox(root) as fresh,fresh() as lab,socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        server=uvicorn.Server(uvicorn.Config(lab.c.app,log_level="error",access_log=False,lifespan="off"))
        worker=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        worker.start()
        for _ in range(100):
            if server.started:break
            time.sleep(.1)
        assert server.started
        port=sock.getsockname()[1]
        command("reverse","--no-rebind","tcp:8000",f"tcp:{port}")
        try:
            pipe="cache/lab-login"
            command("shell","run-as",pkg,"sh","-c",f"'test -p {pipe} || mkfifo {pipe}'")
            with ThreadPoolExecutor(1) as pool:
                future=pool.submit(instrument,"lab","http://127.0.0.1:8000")
                try:
                    subprocess.run(adb+["shell","-T","run-as",pkg,"sh","-c",f"'cat > {pipe}'"],
                        input=(lab.accounts["alice"]+"\n").encode(),timeout=45,check=True,capture_output=True)
                finally:
                    future.result()
        finally:
            command("reverse","--remove","tcp:8000")
            server.should_exit=True
            worker.join(5)


if __name__=="__main__":
    import sys
    emulator(sys.argv[1])

@pytest.mark.parametrize("language",["ta","kn","mr"])
def test_unsupported_analysis_language(language,lab_factory):
    from .test_processing import envelope
    with lab_factory() as lab:
        lab.login()
        env=envelope("manual_payment",dict(intent="send",upi_id="sample@example",
            amount_minor_units=4500,currency="INR")).model_dump(mode="json",exclude_none=True)
        env["language"]=language
        lab.call("analyze",dict(envelope=env),422)
        assert not lab.call("cases")["cases"]


def test_production_without_lab(settings,monkeypatch):
    from app.main import create_app
    from fastapi.testclient import TestClient
    monkeypatch.setenv("TRUSTPAY_LAB","1")
    with TestClient(create_app(settings.model_copy(update={"environment":"production"}))) as c:
        assert c.get("/api/health").status_code==200
        assert c.post("/api/lab/login",json={}).status_code==404
        assert c.get("/api/lab/admin").status_code==404
