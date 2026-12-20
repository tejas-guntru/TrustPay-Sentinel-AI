"""Development only. No payment or external reporting operations."""
from io import BytesIO
from textwrap import wrap
from typing import Literal
from uuid import UUID,uuid4
from fastapi import Depends, HTTPException, Response
from pydantic import Field
from sqlalchemy import select
from reportlab.pdfgen.canvas import Canvas
from app.database.models import AnalysisSession as Case, User, AuditLog, Evidence, FraudReport
from app.database.base import utcnow
from app.security.demo import authenticated, require, router, log, deny, Body
from app.services.journey import append, summary, seal, read, verify
from app.contracts.inputs import InputEnvelope
from app.processing.pipeline import process


def allowed(db,s,write=False):
    u=db.info["user"]
    if not s or s.session_type!="lab" or not (
        (u.role=="user" and u.id==s.user_id) or
        (not write and u.role=="analyst" and u.id==s.analyst_id)):
        deny(db,404)
    return s


def incident(db,id,write=False):
    return allowed(db,db.get(Case,id),write)


@router.get("/cases")
def history(db=Depends(authenticated)):
    u=db.info["user"]
    q=select(Case).filter_by(session_type="lab").order_by(Case.created_at.desc())
    if u.role=="user":
        q=q.filter_by(user_id=u.id)
    elif u.role=="analyst":
        q=q.filter_by(analyst_id=u.id)
    return {"cases":[dict(id=s.id,time=s.created_at,assigned=s.analyst_id is not None)
                     for s in db.scalars(q.limit(50))]}


@router.get("/community")
def community(db=Depends(authenticated)):
    """Only aggregate built-in demonstrations. Never publish submitted payment details."""
    from collections import Counter, defaultdict
    reports = Counter()
    claims = defaultdict(lambda: defaultdict(set))
    seen = set()
    query = (select(FraudReport).join(Case, Case.id==FraudReport.analysis_session_id)
             .where(Case.session_type=="lab").order_by(FraudReport.created_at.desc()).limit(100))
    for report in db.scalars(query):
        if report.analysis_session_id in seen:
            continue
        seen.add(report.analysis_session_id)
        rows = db.scalars(select(Evidence).filter_by(analysis_session_id=report.analysis_session_id))
        for e in rows:
            if str(e.id) not in report.evidence_references:
                continue
            item = verify(db,e)
            if not item or item.get("provenance")!="synthetic":
                continue
            reports[item["scenario"]] += 1
            if item.get("ref") and item["intent"] in ("receive","pay","send"):
                direction = "receive" if item["intent"]=="receive" else "send"
                claims[item["ref"]][direction].add(report.user_id)
    conflicts=sum(any(a!=b for a in v["send"] for b in v["receive"]) for v in claims.values())
    log(db,"community_viewed")
    return dict(scope="Synthetic reports only",conflicts=conflicts,
                basis="Opposite declared directions from distinct reporters for a shared recipient",
                reports=[dict(sample=k,count=v) for k,v in reports.most_common()])


class Invoice(Body):
    reference: UUID
    purpose: Literal["synthetic training invoice"]
    amount_minor_units: int = Field(strict=True,ge=1,le=100000000)
    currency: Literal["INR"]


class SignedInvoice(Body):
    invoice: Invoice
    signature: str = Field(pattern="^[0-9a-f]{128}$")


def invoice_bytes(invoice):
    return b"trustpay-demo-invoice-v1:"+invoice.model_dump_json().encode()


@router.post("/invoices")
def issue_invoice(db=Depends(authenticated)):
    require(db,"user")
    invoice=Invoice(reference=uuid4(),purpose="synthetic training invoice",amount_minor_units=15050,currency="INR")
    key=db.info["state"].demo_issuer
    log(db,"synthetic_invoice_issued",invoice.reference)
    return SignedInvoice(invoice=invoice,signature=key.sign(invoice_bytes(invoice)).hex())


@router.post("/invoices/verify")
def verify_invoice(body:SignedInvoice,db=Depends(authenticated)):
    from cryptography.exceptions import InvalidSignature
    require(db,"user")
    try:
        db.info["state"].demo_issuer.public_key().verify(
            bytes.fromhex(body.signature),invoice_bytes(body.invoice))
        valid=True
    except InvalidSignature:
        valid=False
    log(db,"synthetic_invoice_checked",body.invoice.reference)
    return {"valid":valid,"scope":"Synthetic issuer for this server session only"}


class Submission(Body):
    device: Literal["sample-A","sample-B"] | None = None
    sample: str=Field(default="reviewed",max_length=24)
    envelope: InputEnvelope|None=None
    case: UUID|None=None


@router.post("/analyze")
def analyze(body:Submission,db=Depends(authenticated)):
    require(db,"user")
    if body.case:
        s=incident(db,body.case,True)
    else:
        s=Case(user_id=db.info["actor"],request_id=db.info["rid"],session_type="lab")
        db.add(s)
        db.flush()
        log(db,"analysis_created",s.id)
    if body.envelope and body.device:
        raise HTTPException(422)
    if body.envelope:
        return append(db,s,"reviewed",process(body.envelope))
    return append(db,s,body.sample,device=body.device)


@router.get("/cases/{id}")
def get_case(id:UUID,db=Depends(authenticated)):
    s=incident(db,id)
    log(db,"evidence_access",id)
    result=summary(db,s)
    result["notes"]=notes(db,id)
    result["reports"]=[dict(id=r.id,time=r.created_at,draft=r.sanitized_summary)
        for r in db.scalars(select(FraudReport).filter_by(analysis_session_id=id).order_by(FraudReport.created_at.desc()))]
    return result


@router.post("/verify/{id}")
def integrity(id:UUID,db=Depends(authenticated)):
    e=db.get(Evidence,id)
    if not e or not e.sealed:
        deny(db,404)
    incident(db,e.analysis_session_id)
    log(db,"integrity_verified",id)
    return dict(match=verify(db,e) is not None,modified_copy_matches=verify(db,e,True) is not None)


def render(lines):
    out=BytesIO()
    pdf=Canvas(out,pagesize=(595,842))
    y=790
    for i,line in enumerate(lines):
        for row in wrap(line,90):
            if y<55:
                pdf.showPage()
                y=790
            pdf.setFont("Helvetica-Bold" if i==0 else "Helvetica",17 if i==0 else 10)
            pdf.drawString(38,y,row)
            y-=17
        y-=5
    pdf.save()
    return out.getvalue()


class Note(Body):
    note:Literal["reported_cancelled","verify_independently"]


def notes(db,id):
    return [a.occurred_at.isoformat()+" "+a.action for a in db.scalars(select(AuditLog).filter_by(
        entity_type="demo",entity_id=id).where(AuditLog.action.in_(["reported_cancelled","verify_independently"]))
        .order_by(AuditLog.occurred_at).limit(25))]


@router.post("/cases/{id}/notes")
def add_note(id:UUID,body:Note,db=Depends(authenticated)):
    incident(db,id)
    require(db,"user" if body.note=="reported_cancelled" else "analyst")
    log(db,body.note,id)
    db.commit()
    return {"saved":True}


class Loss(Body):
    loss_minor: int|None=Field(None,ge=0,le=10**10,strict=True)


@router.post("/cases/{id}/reports")
def report(id:UUID,body:Loss,db=Depends(authenticated)):
    s=incident(db,id,True)
    data=summary(db,s)
    if any(i["integrity"]!="match" for i in data["timeline"]):
        raise HTTPException(409)
    rid=uuid4()
    now=utcnow()
    draft=(f"Please review a possible payment incident. {len(data['timeline'])} observations. "
           f"{data['journey']}. Prototype level {data['level']}. No settlement verified.")
    loss="not supplied" if body.loss_minor is None else f"INR {body.loss_minor/100:.2f}"
    lines=["TrustPay Sentinel AI incident report","SYNTHETIC DEVELOPMENT DEMO | Not submitted",
        f"Report {rid} generated {now.isoformat()}",f"Incident {id}",draft,
        f"Prototype index {data['score'] if data['score'] is not None else 'UNKNOWN'} / 100",
        f"User-reported loss {loss}",*data["warnings"],"Chronology and evidence inventory"]
    for t in data["timeline"]:
        amount=f"INR {t['amount']/100:.2f}" if t["amount"] else "amount unavailable"
        lines.extend([f"{t['time']} | {t['source']} | {t['scenario']} | {t['provenance']}",
            f"{t['recipient']} {amount} | intent {t['intent']} | action {t['action']} | {t['level']}",
            f"Familiarity {t['familiarity']} | Indicators "+(", ".join(t["signals"]) or "none established"),
            f"{t['type']} {t['evidence']} | {t['integrity']}", "SHA-256 "+t["sha256"]])
    lines.extend(notes(db,id))
    lines.extend([data["next_step"],"Complaint draft - "+draft,
        "Contact your bank or payment app. India: 1930 or https://cybercrime.gov.in/",
        "Unverified reports and model inferences. Hashes check stored content, not authenticity."])
    db.add(FraudReport(id=rid,user_id=s.user_id,analysis_session_id=id,report_type="demo",
        sanitized_summary=draft,created_at=now,evidence_references=[i["evidence"] for i in data["timeline"]],
        document=seal(db,str(rid),render(lines))))
    log(db,"report_created",rid)
    db.commit()
    return dict(id=rid,draft=draft,time=now)


@router.get("/reports/{id}/pdf")
def pdf(id:UUID,db=Depends(authenticated)):
    r=db.get(FraudReport,id)
    if not r or not r.document:
        deny(db,404)
    incident(db,r.analysis_session_id)
    log(db,"report_access",id)
    return Response(read(db,str(id),r.document),media_type="application/pdf",headers={"Cache-Control":"no-store"})


@router.post("/admin/{id}/assign")
def assign(id:UUID,db=Depends(authenticated)):
    require(db,"admin")
    s=db.get(Case,id)
    analyst=db.scalar(select(User).filter_by(external_auth_id="lab-analyst",role="analyst",is_active=True))
    if not s or s.session_type!="lab" or not analyst:
        deny(db,404)
    s.analyst_id=analyst.id
    log(db,"assigned",id)
    db.commit()
    return {"assigned":True}


@router.get("/admin")
def audit(db=Depends(authenticated)):
    require(db,"admin")
    return dict(accounts=[dict(id=u.id,name=u.display_name,active=u.is_active,role=u.role)
        for u in db.scalars(select(User).where(User.password_hash.is_not(None)))],
        audit=[dict(action=a.action,time=a.occurred_at,result=a.sanitized_metadata["outcome"])
            for a in db.scalars(select(AuditLog).filter_by(entity_type="demo").order_by(AuditLog.occurred_at.desc()).limit(30))])


class Change(Body):
    active:bool
    role:Literal["user","analyst"]


@router.post("/admin/{id}/account")
def change(id:UUID,body:Change,db=Depends(authenticated)):
    require(db,"admin")
    u=db.get(User,id)
    if not u or not u.password_hash or u.role=="admin" or u.id==db.info["actor"]:
        deny(db)
    u.role=body.role
    u.is_active=body.active
    u.session_key=None
    log(db,"role_status_changed",id)
    db.commit()
    return {"updated":True}
