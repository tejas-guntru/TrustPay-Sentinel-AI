"""Disposable SQLite snapshots and real lab authentication, without persisted tokens."""
import os
import secrets
import shutil
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter_ns
from uuid import UUID,uuid4
from unittest.mock import patch

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,func

from app.core.config import Settings
from app.database.models import Evidence,FraudReport,User
from app.database.session import make_engine,transaction
from app.main import create_app
from app.security.demo import seed
from .conftest import migrate,command
from .test_processing import envelope
from .test_feature_validation import frozen


@contextmanager
def sandbox(root):
    root=Path(root)
    source=root/"seed.db"
    with patch.dict(os.environ,TRUSTPAY_LAB="1",LAB_SIGN=secrets.token_hex(32),LAB_SEAL=secrets.token_hex(32)):
        cfg=Settings(_env_file=None,environment="development",database_url="sqlite:///"+str(source),
            database_echo=False,recipient_hmac_key=secrets.token_hex(32),log_level="ERROR")
        engine=make_engine(cfg)
        migrate(engine,command.upgrade,"head")
        engine.dispose()
        accounts=seed(cfg)
        with transaction(engine) as db:
            assert all(h.startswith("$argon2id$") for h in db.scalars(select(User.password_hash).where(User.password_hash!=None)))
        @contextmanager
        def fresh():
            dest=root/(uuid4().hex+".db")
            shutil.copyfile(source,dest)
            settings=Settings(_env_file=None,environment="development",database_url="sqlite:///"+str(dest),
                database_echo=False,recipient_hmac_key=cfg.recipient_hmac_key,log_level="ERROR")
            app=create_app(settings)
            with TestClient(app,base_url="http://testclient/api/lab/",raise_server_exceptions=False) as client:
                yield Lab(client,accounts)
            dest.unlink(missing_ok=True)
        yield fresh


class Lab:
    def __init__(self,client,accounts):
        self.c=client
        self.accounts=accounts
        self.times=[]
        self.actual={}

    def call(self,path,body=None,want=200):
        start=perf_counter_ns()
        r=self.c.get(path) if body is None else self.c.post(path,json=body)
        self.times.append(dict(op="generate_pdf" if path.endswith("/reports") else path.split("/")[0],ms=(perf_counter_ns()-start)/1e6,http=r.status_code))
        assert r.status_code==want,f"{path.split('/')[0]} HTTP {r.status_code} expected {want}"
        if want!=200:return
        if path.endswith("/pdf"):
            assert r.content.startswith(b"%PDF") and b"%%EOF" in r.content
            assert r.headers["cache-control"]=="no-store"
            return r.content
        return r.json()

    def login(self,user="alice"):
        r=self.call("login",dict(name=user,password=self.accounts[user]))
        self.c.headers["authorization"]="Bearer "+r["token"]
        assert self.call("me")["name"]==user

    def check(self,c):
        assert self.c.get("http://testclient/api/health").json()["status"]=="healthy"
        self.login()
        p=c["payload"]
        integrated=c["key"]=="integrated"
        op="integrated" if integrated else p["operation"]
        self.actual["operation"]=op
        if integrated:
            env=envelope("manual_payment",p,**c["context"]).model_dump(mode="json",exclude_none=True)
            env["client_request_id"]="eval-"+c["id"]
            body=dict(envelope=env)
        else:body=dict(sample=p["sample"])
        data=self.call("analyze",body)
        cid=data["id"]
        case="cases/"+cid
        ev=data["timeline"][0]
        eid=ev["evidence"]
        verify="verify/"+eid
        reports=case+"/reports"
        admin="admin/"+cid+"/assign"
        prediction=None if data["score"] is None else data["level"] in ("HIGH","CRITICAL")
        if integrated:
            self.actual.update(score=data["score"],level=data["level"],prediction=prediction,
                recommendation=data["next_step"],signals=ev["signals"],warnings=data["warnings"],
                engines={m["id"]:m["result"] for m in data["outputs"]})
            assert len(data["outputs"])==20 and data["next_step"] and len(data["timeline"])==1
            assert all(m["result"]!="failed" for m in data["outputs"])
            assert self.call(case)["score"]==data["score"]
        if op in ("tamper","hash","sealed"):
            with transaction(self.c.app.state.engine) as db:
                row=db.get(Evidence,UUID(eid))
                assert row.sealed and b'"signals"' not in row.sealed and len(row.sha256_hash)==64
                if op=="tamper":row.sealed=row.sealed[:-1]+bytes([row.sealed[-1]^1])
                if op=="hash":row.sha256_hash="0"*64
            if op!="sealed":
                assert not self.call(verify,{})["match"]
                self.call(reports,{},409)
                return
        if op=="missing":return self.call("verify/"+str(uuid4()),{},404)
        if op=="bad_id":return self.call("cases/not-a-uuid",want=422)
        if op=="invalid_loss":return self.call(reports,dict(loss_minor=-1),422)
        if op=="empty_verify":return self.call("verify/invalid",{},422)
        if op=="interrupted":
            r=self.c.post(reports,content=b'{"loss_minor":',headers={"Content-Type":"application/json"})
            assert r.status_code==422 and self.call(case)["id"]==cid
            return
        if op=="render_failure":
            with patch("app.api.routes.lab.render",side_effect=OSError("synthetic interruption")):
                self.call(reports,{},500)
            with transaction(self.c.app.state.engine) as db:
                assert not db.scalar(select(func.count()).select_from(FraudReport))
            return
        if op=="duplicate":assert len(self.call("analyze",dict(body,case=cid))["timeline"])==1
        if op=="timeline":assert len(self.call("analyze",dict(sample="contact",case=cid))["timeline"])==2
        if op=="note":assert self.call(case+"/notes",dict(note="reported_cancelled"))["saved"]
        assert self.call(verify,{})==dict(match=True,modified_copy_matches=False)
        assert self.call(case)["timeline"][0]["integrity"]=="match"
        if not integrated or prediction:
            doc=self.call(reports,dict(loss_minor=100+p.get("index",0)))
            assert "No settlement verified" in doc["draft"]
            pdf="reports/"+doc["id"]+"/pdf"
            content=self.call(pdf)
            if op in ("preview","export"):assert content==self.call(pdf)
        else:
            with transaction(self.c.app.state.engine) as db:
                assert not db.scalar(select(func.count()).select_from(FraudReport))
        if integrated:
            self.call("logout",{})
            self.call("me",want=401)
            self.login("bob")
            self.call(case,want=404)
            self.call(verify,{},404)
            if prediction:self.call(pdf,want=404)
            self.call("logout",{})
            self.actual["workflow"]=True
            return
        if op in ("foreign","foreign_case","foreign_pdf","foreign_verify","unassigned"):
            self.login("analyst" if op=="unassigned" else "bob")
            self.call(case,want=404)
            self.call(pdf,want=404)
            self.call(verify,{},404)
        if op in ("assign","analyst","admin"):
            self.login("admin")
            assert self.call("admin")["audit"]
            assert self.call(admin,{})["assigned"]
            self.login("analyst")
            assert self.call(pdf)==content
        if op in ("logout","revoked"):
            self.call("logout",{})
            self.call("me",want=401)
        if op=="relogin":
            old=self.c.headers["authorization"]
            self.login()
            assert self.c.get("me",headers={"authorization":old}).status_code==401
        if op in ("password","unknown","malformed","invalid_name","throttle"):
            body=dict(name="unknown" if op=="unknown" else "alice",password="invalid")
            if op=="invalid_name":body["name"]="invalid<>"
            if op=="malformed":body={}
            self.call("login",body,422 if op in ("malformed","invalid_name") else 401)
            if op=="throttle":
                for _ in range(10):self.call("login",body,401)
                self.call("login",body,429)
        if op=="admin_denied":self.call("admin",want=403)
        if op=="change":self.call("admin/"+self.call("me")["id"]+"/account",dict(active=True,role="analyst"),403)
        if op in ("jwt","expired","no_auth"):
            token=self.c.headers.pop("authorization")[7:]
            if op=="expired":
                sign=self.c.app.state.sign
                claims=jwt.decode(token,sign,algorithms=["HS256"])
                self.c.headers["authorization"]="Bearer "+jwt.encode(dict(claims,exp=1),sign,algorithm="HS256")
            if op=="jwt":self.c.headers["authorization"]="Bearer invalid"
            self.call("me",want=401)


@pytest.fixture(scope="module")
def lab_factory(tmp_path_factory):
    with sandbox(tmp_path_factory.mktemp("flows")) as factory:yield factory


@pytest.mark.parametrize("case",[c for c in frozen() if c["key"] in ("R3","R4","integrated")],ids=lambda c:c["id"])
def test_workflow(case,lab_factory):
    with lab_factory() as lab:
        lab.check(case)
        if case["key"]=="integrated":
            if lab.actual["prediction"] is None:pytest.skip("Abstention")
            assert lab.actual["prediction"]==case["expected"]
