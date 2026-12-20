"""Prototype index. Never a calibrated probability or permission to pay."""
import re
from .training import infer, signals

WEIGHTS = dict(intent=25, social=20, relationship=15, identity=15,
               behaviour=10, channel=10, network=5)
GROUPS = dict(intent=["contradiction"], social=["scam","voice","language"],
              relationship=["new"], identity=["identity","reputation"],
              behaviour=["amount","behavior","account"], channel=["qr","url"],
              network=["graph","cluster","history"])
ORDER = ["scam","contradiction","amount","new","identity","reputation","behavior","qr","debit"]


def band(score):
    return "CRITICAL" if score>75 else "HIGH" if score>50 else "MEDIUM" if score>25 else "LOW"


def assess(f, x):
    x=dict(x)
    raw=infer("risk",signals([x.get(k) for k in ORDER]))[0] if any(k in x for k in ORDER[:-1]) else None
    groups={g:round(100*max(x[k] for k in keys if k in x))
            for g,keys in GROUPS.items() if any(k in x for k in keys)}
    rules={}
    if x.get("contradiction") and x.get("debit"):
        rules["incompatible payment direction"]=92
    if x.get("amount_conflict"):
        rules["declared and requested amounts differ"]=78
    if x.get("credentials"):
        rules["credential disclosure requested"]=90
    if x.get("confirmation"):
        rules["trusted confirmation differs"]=94
    if x.get("changed"):
        rules["unusual request to familiar recipient"]=78
    if x.get("identity",0)>=.75:
        rules["recipient mismatch"]=78
    if x.get("amount",0)>=.7 and x.get("spike",True):
        rules["amount outside pattern"]=65
    if x.get("scam",0)>=.8:
        rules["scam language"]=72
    if x.get("new",0)>=.45 and x.get("unexplained_value"):
        rules["new recipient and substantial unexplained value"]=48
    if x.get("burst"):
        rules["rapid failed requests"]=82
    if x.get("new",0)>=.45 and x.get("behavior",0)>=.8:
        rules["new recipient and unusual behaviour"]=80
    if sum(v>=70 for v in groups.values())>=2:
        rules["multiple warning groups"]=80
    if x.get("receipt"):
        rules["inconsistent receipt"]=70
    if x.get("template"):
        rules["known template"]=85
    if x.get("fee"):
        rules["advance fee request"]=76
    total=sum(WEIGHTS[g] for g in groups)
    details=dict(raw_ml=raw,groups=groups,rules=rules,weight_coverage=total)
    if not groups and not rules:
        return None,None,dict(details,missing="meaningful evidence")
    # Remove missing groups from the denominator. Limit single-signal influence.
    if "relationship" in groups:
        groups["relationship"]=min(50,groups["relationship"])
    weighted=sum(v*WEIGHTS[g] for g,v in groups.items())/max(1,total)
    score=round(.75*weighted+.25*(raw if raw is not None else weighted))
    if len(groups)<2 or sum(v>=65 for v in groups.values())<2:
        score=min(score,75)
    if groups and max(groups.values())<=15:
        score=min(score,15)
    score=max([score,*rules.values()])
    return band(score),score,dict(details,adjusted=score)


def enrich(f,x,prior,text):
    for key,name in (("3.6","language"),("3.14","voice"),("3.8","url"),("graph","graph"),
                     ("cluster","cluster"),("account","account"),("history","history")):
        m=prior.get(key)
        if m and m.risk_score is not None and m.classification!="SYSTEM_ANOMALY":
            x[name]=m.risk_score/100
    amount=f.get("amount_minor_units")
    x["amount_conflict"]=bool(f.get("amount_mismatch") or (amount and any(
        f.get(k) is not None and f[k]!=amount for k in ("expected_amount_minor_units","instruction_amount"))))
    labels={k:m.classification for k,m in prior.items()}
    x["spike"]=bool(prior.get("3.4") and prior["3.4"].observations.get("spike"))
    fam=prior.get("3.3")
    if fam and fam.classification=="UNFAMILIAR_PATTERN":
        x["changed"]=fam.observations.get("relationship_status")=="FAMILIAR"
        x.pop("new",None)
        x["behavior"]=.8
    if labels.get("3.3")=="KNOWN_SCAM_PATTERN":
        x["template"]=True
    if labels.get("3.9")=="MISMATCH" and labels.get("3.7")=="QR_REVIEW":
        x.pop("qr",None)
    x["receipt"]=labels.get("3.12")=="RECEIPT_INCONSISTENT"
    x["confirmation"]=labels.get("3.12")=="CONFIRMATION_MISMATCH"
    x["credentials"]=bool(re.search(r"(share|send|give|enter|tell).{0,24}\b(otp|pin|password)\b",text)
        and not re.search(r"never|do not|don't",text))
    x["fee"]=f.get("requested_action")=="approve_collect" and "verification fee" in text
    if x.get("debit") and not (f.get("intent")=="receive" or f.get("payment_purpose")=="refund"
        or f.get("requested_action")=="approve_collect" and "refund" in text):
        x.pop("contradiction",None)
    x["unexplained_value"]=(f.get("amount_minor_units") or 0)>=1000000 and not text
    return x
