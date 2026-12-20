"""Bounded, owner-scoped timelines of reviewed observations."""
from time import monotonic
from uuid import UUID,uuid4
import json
import os
from hashlib import sha256
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
import networkx as nx
from fastapi import HTTPException
from sqlalchemy import select
from app.database.base import utcnow
from app.database.models import ScamEvent, Evidence, GraphEdge
from app.database.repositories.recipient_repository import RecipientRepository
from app.detection_models.demo import scenario, prepare, cases
from app.detection_models.runner import run, observations
from app.security.demo import log

STEPS=[
    ("phone_call","Shopping company support calling. Receive your INR 2000 refund.",None,"receive"),
    ("phone_call","Send a small verification fee to activate the refund.",1000,"send"),
    ("payment_app","Approve collect for your refund.",200000,"approve_collect"),
    ("messaging_app","Send a further payment now to release the refund.",500000,"send"),
]


def sample(name):
    if name in ("friend","spike","cold","direction"):
        return (*scenario(dict(friend=71,spike=75,cold=0,direction=76)[name]),"", "manual")
    if name in ("telugu","qr","receipt"):
        _,_,p,c=list(cases())[dict(telugu=3,qr=4,receipt=5)[name]]
        return p,c,"","qr" if name=="qr" else "manual"
    if name=="hospital":
        return prepare(payload=dict(upi_id="hospital@demo",amount_minor_units=6500000,
            currency="INR",intent="pay",note="Urgent hospital admission deposit"),
            context=dict(requested_action="send",payment_purpose="other")),None,"","manual"
    if name not in ("contact","fee","collect","further","refund","rent","food"):
        raise HTTPException(422)
    if name in ("rent","food"):
        channel,text,amount,action="manual",name,10000 if name=="food" else 1200000,"send"
    else:
        channel,text,amount,action=STEPS[("contact","fee","collect","further").index(name) if name!="refund" else 2]
    if amount is None:
        p=prepare("scam_message",dict(sanitized_text=text,source_channel="manual",language="en"))
    else:
        refund="refund" in text
        p=prepare(payload=dict(upi_id="desk@demo",amount_minor_units=amount,currency="INR",
            intent="receive" if refund else "pay",note=text),
            context=dict(requested_action=action,payment_purpose="refund" if refund else "other"))
    return p,None,text,channel


def seal(db,key,data):
    nonce=os.urandom(12)
    return nonce+AESGCM(db.info["state"].seal).encrypt(nonce,data,key.encode())


def read(db,key,data):
    return AESGCM(db.info["state"].seal).decrypt(data[:12],data[12:],key.encode())


def verify(db,e,tamper=False):
    try:
        data=read(db,str(e.id),e.sealed)
        if sha256(data+(b"!" if tamper else b"")).hexdigest()==e.sha256_hash:
            return json.loads(data)
    except InvalidTag:
        pass
    return None


def inventory(db,s):
    rows=db.scalars(select(Evidence).filter_by(analysis_session_id=s.id).order_by(Evidence.collected_at)).all()
    return [(e,verify(db,e)) for e in rows]


def similarities(items):
    """Only compare synthetic phrases inside this case. Never return original phrases."""
    texts = [i.get("phrase") or i.get("message", "") for i in items]
    if not any(len(s.split()) >= 3 for s in texts):
        return None
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    try:
        vectors = TfidfVectorizer(ngram_range=(1,2), max_features=2048).fit_transform(texts)
    except ValueError:  # empty vocabulary
        return None
    return cosine_similarity(vectors)


def correlate(items):
    graph=nx.DiGraph()
    warnings=[]
    matrix = similarities(items)
    for i,item in enumerate(items):
        graph.add_node(i)
        for j,earlier in enumerate(items[:i]):
            if not 0<=item["at"]-earlier["at"]<=3600:
                continue
            links = [name for name in ("ref","thread","device")
                     if item.get(name) and item[name]==earlier.get(name)]
            sim = float(matrix[i,j]) if matrix is not None else 0
            if (sim >= .72 and min(len((v.get("phrase") or v.get("message","")).split()) for v in (earlier,item)) >= 3
                    and set(item["signals"]).intersection(earlier["signals"])):
                links.append("phrase")
            if not links:
                continue
            graph.add_edge(j,i,reasons=links,similarity=round(sim,3))
            if links == ["phrase"]:
                continue  # similar words alone cannot establish escalation
            if item["action"] not in ("send","approve_collect"):
                continue
            if "refund claim" in earlier["signals"]:
                warnings.append("Refund followed by outgoing demand")
            if "credentials" in earlier["signals"]:
                warnings.append("Credential request before payment")
            if "QR mismatch" in earlier["signals"] and item["pressure"]:
                warnings.append("Pressure after QR warning")
            if earlier["amount"] and item["amount"] and item["amount"]>earlier["amount"] and (
                    earlier["signals"] or item["signals"]):
                warnings.append("Escalating demand after warning")
    return graph,list(dict.fromkeys(warnings))


def summary(db,s):
    pairs=inventory(db,s)
    timeline=[]
    for e,item in pairs:
        info=dict(evidence=str(e.id),sha256=e.sha256_hash,time=e.collected_at.isoformat(),
                  type=e.evidence_type,size=e.file_size_bytes,integrity="match" if item else "MISMATCH")
        if item:
            info.update({k:v for k,v in item.items() if k not in ("ref","thread","device","phrase","outputs","at","dedup")})
        timeline.append(info)
    items=[item for _,item in pairs if item]
    graph,warnings=correlate(items)
    # Keep timeline indexes stable even when a sealed row fails verification.
    indexes=[i for i,(_,item) in enumerate(pairs) if item]
    graph=nx.relabel_nodes(graph,dict(enumerate(indexes)))
    relations=[dict(start=u,end=v,**meta) for u,v,meta in graph.edges(data=True)]
    components=[sorted(c) for c in nx.weakly_connected_components(graph)]
    paths=[list(nx.bfs_tree(graph,root)) for root in graph if graph.in_degree(root)==0]
    scores=[v["score"] for v in items if v["score"] is not None]
    if warnings:
        scores.append(90 if len(warnings)>1 else 80)
    score=max(scores,default=None)
    from app.detection_models.context_score import band
    return dict(id=str(s.id),source="Development demo",timeline=timeline,links=graph.number_of_edges(),
        edges=list(graph.edges),relations=relations,components=components,traversals=paths,
        incomplete=sum(not x.get("amount") or not x.get("ref") for x in items),
        radar="linked warnings" if warnings else "insufficient linked evidence",
        stage=5 if any("Escalating" in w for w in warnings) else items[-1]["stage"] if items else None,
        journey="Potential manipulation" if warnings else "No linked escalation established",
        warnings=warnings,score=score,level=band(score) if score is not None else "UNKNOWN",
        next_step="Pause. Independently verify the recipient and preserve evidence." if warnings or (score or 0)>50
            else "Check the recipient independently. No guarantee of safety.",
        outputs=items[-1]["outputs"] if items else [])


def append(db,s,name,prepared=None,device=None):
    start=monotonic()
    p,c,text,channel=sample(name) if prepared is None else (prepared,None,"","manual")
    f=observations(p)
    kind=p.normalized_input.input_type.value
    if device and prepared is not None:
        raise HTTPException(422)  # device fixtures are synthetic only
    if prepared is not None:
        # Scope similarity to encrypted case evidence. Exclude the raw note from responses.
        channel = f.get("source") if f.get("source") in ("sms","messaging_app","phone_call","qr","payment_app","email") else "manual"
    stable={k:v for k,v in f.items() if k!="captured_at"}
    fingerprint=sha256(json.dumps([name,kind,stable,device] if device else [name,kind,stable],sort_keys=True,default=str).encode()).hexdigest()
    pairs=inventory(db,s)
    if any(item is None for _,item in pairs):
        raise HTTPException(409)
    if any(item["dedup"]==fingerprint for _,item in pairs):
        return summary(db,s)
    if len(pairs)>=24:
        raise HTTPException(409)
    def check():
        if monotonic()-start>db.info["state"].analysis_timeout:
            raise HTTPException(504)
    outputs={m.model_id:m for m in run(p,c,check)}
    risk=outputs["risk"]
    fam=outputs["3.3"]
    action=f.get("requested_action","unknown")
    address=f.get("recipient_identifier")
    rid=RecipientRepository(db,db.info["state"].settings).get_or_create(address,"upi_id") if address else None
    amount=f.get("amount_minor_units")
    signals=list(risk.observations.get("rules",{}))
    if f.get("refund_count") or "refund" in text.lower() or f.get("payment_purpose")=="refund":
        signals.append("refund claim")
    if risk.observations.get("rules",{}).get("credential disclosure requested"):
        signals.append("credentials")
    if outputs["3.7"].classification=="QR_REVIEW":
        signals.append("QR mismatch")
    if outputs["3.5"].classification=="SCAM":
        signals.append("suspicious language")
    if outputs["3.2"].classification=="CONTRADICTION":
        signals.extend(outputs["3.2"].observations.get("issues",[]))
    event_id=uuid4()
    event_type="qr_received" if kind=="qr_code" else "payment_requested" if amount else "message_received"
    event=ScamEvent(id=event_id,user_id=s.user_id,analysis_session_id=s.id,recipient_id=rid,
        channel=channel,event_type=event_type,event_data=dict(amount_minor_units=amount))
    db.add(event)
    db.flush()
    item=dict(phrase=f.get("normalized_text","")[:500],device=device,event=str(event_id),at=event.occurred_at.timestamp(),dedup=fingerprint,
        ref=str(rid) if rid else None,thread="refund-call" if text in [v[1] for v in STEPS] else None,
        source=channel,kind=kind,scenario=name,provenance="synthetic" if prepared is None else "reviewed metadata",
        verified=False,message=text,recipient="***"+address[-2:] if address else "unknown",amount=amount,
        action=action,intent=f.get("intent","unknown"),signals=signals,pressure=bool(f.get("urgency_count")),
        stage=4 if "credentials" in signals else 3 if amount else 2 if "support calling" in text else 1,
        score=risk.risk_score,level=risk.classification or "UNKNOWN",raw=risk.observations.get("raw_ml"),
        coverage=risk.observations.get("weight_coverage",0),groups=risk.observations.get("groups",{}),
        relationship=fam.observations.get("relationship_status",fam.classification or "INSUFFICIENT_EVIDENCE"),
        pattern=fam.observations.get("pattern_status","INSUFFICIENT_EVIDENCE"),
        familiarity=fam.classification or "INSUFFICIENT_EVIDENCE",details=fam.observations.get("explanation",""),
        outputs=[dict(id=k,name=m.model_name,result=m.classification or m.execution_status.value,
                      score=m.risk_score,missing=m.missing_evidence,ms=m.execution_time_ms) for k,m in outputs.items()])
    graph,_=correlate([i for _,i in pairs]+[item])
    for j in graph.predecessors(len(pairs)):
        previous=pairs[j][1]
        db.add(GraphEdge(user_id=s.user_id,source_event_id=UUID(previous["event"]),
            target_event_id=event_id,relationship_type="temporal_relationship",relationship_strength=.8,
            evidence_reference=str(pairs[j][0].id)))
    data=json.dumps(item,sort_keys=True,separators=(",",":")).encode()
    eid=uuid4()
    evidence=Evidence(id=eid,analysis_session_id=s.id,evidence_type=dict(qr_code="qr_image",
        voice_transcript="transcript",invoice="invoice",payment_receipt="payment_receipt",
        screenshot="screenshot",scam_message="message",sms="message").get(kind,"message" if text else "transaction_reference"),
        storage_reference=eid.hex,sha256_hash=sha256(data).hexdigest(),sealed=seal(db,str(eid),data),
        file_size_bytes=len(data),integrity_status="hashed",mime_type="application/json")
    db.add(evidence)
    log(db,"evidence_created",eid)
    s.completed_at=utcnow()
    s.status="completed"
    db.flush()
    result=summary(db,s)
    check()
    result["ms"]=round((monotonic()-start)*1000)
    db.commit()
    return result
