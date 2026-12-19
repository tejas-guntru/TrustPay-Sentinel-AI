import os
from pathlib import Path
import secrets
import jwt
from uuid import UUID
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import create_app
from app.database.models import Evidence,GraphEdge,AuditLog
from app.database.session import transaction
from app.security.demo import seed
from .test_processing import envelope, PAYLOADS_DATA


def test_lab(settings,migrated,monkeypatch):
    settings=settings.model_copy(update={"environment":"development"})
    monkeypatch.setenv("TRUSTPAY_LAB","1")
    for k in ("LAB_SIGN","LAB_SEAL"):
        monkeypatch.setenv(k,secrets.token_hex(32))
    accounts=seed(settings)
    app=create_app(settings)
    with TestClient(app,base_url="http://testclient/api/lab/") as c:
        def login(name):
            res=c.post("login",json=dict(name=name,password=accounts[name]))
            assert res.status_code==200,res.text
            c.headers["authorization"]="Bearer "+res.json()["token"]
        def post(path,**kwargs):
            r=c.post(path,json=kwargs)
            assert r.status_code==200,r.text
            return r.json()
        assert c.get("me").status_code==401
        assert c.post("login",json=dict(name="alice",password="bad")).status_code==401
        login("alice")
        token=c.headers["authorization"][7:]
        payload=jwt.decode(token,app.state.sign,algorithms=["HS256"])
        payload["exp"]=1
        c.headers["authorization"]="Bearer "+jwt.encode(payload,app.state.sign,algorithm="HS256")
        assert c.get("me").status_code==401
        c.headers["authorization"]="Bearer invalid"
        assert c.get("me").status_code==401
        c.headers["authorization"]="Bearer "+token
        assert c.get("admin").status_code==403
        for name in ("friend","spike","refund","telugu","qr","hospital","receipt","cold","direction"):
            data=post("analyze",sample=name)
            assert len(data["outputs"])==20
            print(name,data["score"],data["ms"],data["timeline"][0]["signals"])
            if name=="friend": assert data["score"]<=25
            if name in ("spike","direction","refund"): assert data["score"]>=76
            if name=="hospital": assert (data["score"] or 0)<76
            if name=="cold": assert data["score"] is None
        for kind,p in PAYLOADS_DATA.items():
            post("analyze",envelope=envelope(kind,p).model_dump(mode="json",exclude_none=True))
        other=post("analyze",sample="food")["id"]
        assert not post("analyze",sample="rent",case=other)["warnings"]
        id=post("analyze",sample="contact")["id"]
        for name in ("fee","collect","collect","further"):
            data=post("analyze",sample=name,case=id)
        assert len(data["timeline"])==4 and data["stage"]==5 and data["links"]==6
        assert "Pause" in data["next_step"]
        eid=data["timeline"][0]["evidence"]
        assert post("verify/"+eid)==dict(match=True,modified_copy_matches=False)
        post("cases/"+id+"/notes",note="reported_cancelled")
        report=post("cases/"+id+"/reports")
        path="reports/"+report["id"]+"/pdf"
        pdf=c.get(path)
        assert pdf.content.startswith(b"%PDF")
        if os.getenv("LAB_EXPORT")=="1":
            Path("sample-incident.pdf").write_bytes(pdf.content)
        with transaction(migrated) as db:
            row=db.get(Evidence,UUID(eid))
            assert b"Shopping" not in row.sealed
            assert db.scalar(select(GraphEdge))
        post("logout")
        assert c.get("me").status_code==401
        login("bob")
        assert not c.get("cases").json()["cases"]
        assert c.get(path).status_code==404
        assert c.get("cases/"+id).status_code==404
        assert c.post("verify/"+eid,json={}).status_code==404
        assert c.post("analyze",json=dict(case=id,sample="rent")).status_code==404
        assert c.post("admin/"+id+"/assign",json={}).status_code==403
        login("analyst")
        assert c.get(path).status_code==404
        login("admin")
        assert c.get(path).status_code==404
        post("admin/"+id+"/assign")
        assert c.get("admin").json()["audit"]
        login("analyst")
        post("cases/"+id+"/notes",note="verify_independently")
        assert len(c.get("cases/"+id).json()["notes"])==2
        assert c.get(path).content==pdf.content
        assert c.get("cases/"+other).status_code==404
        assert c.post("cases/"+id+"/reports",json={}).status_code==404
        with transaction(migrated) as db:
            e=db.get(Evidence,UUID(eid))
            e.sealed=e.sealed[:-1]+bytes([e.sealed[-1]^1])
            assert all("desk@" not in str(a.sanitized_metadata) for a in db.scalars(select(AuditLog)))
        assert not post("verify/"+eid)["match"]
