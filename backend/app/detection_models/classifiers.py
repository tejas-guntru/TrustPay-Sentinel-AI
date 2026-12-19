"""Independent, prototype-only classifiers and evidence checks."""
from difflib import SequenceMatcher
import re
import unicodedata
from cryptography.exceptions import InvalidSignature
from .training import infer, signals

DEBIT={"send","approve_collect"}
TEXT_KEYS=("normalized_text","note","purpose_description","details","invoice_purpose")


def text_of(f):
    return " ".join(dict.fromkeys(f[k] for k in TEXT_KEYS if f.get(k))).casefold()


def contradictions(f):
    text=text_of(f)
    debit=f.get("requested_action") in DEBIT
    issues=[]
    if debit and (f.get("intent")=="receive" or f.get("payment_purpose")=="refund" or
                  f.get("refund_count") or re.search("refund|रिफंड|రిఫండ్",text)):
        issues.append("receive request requires debit")
    if f.get("requested_action")=="approve_collect" and re.search(r"verification fee|unlock.*loan|activate.*refund",text):
        issues.append("collect for advance fee")
    if f.get("amount_mismatch") or (f.get("expected_amount_minor_units") and f.get("amount_minor_units") and
            f["expected_amount_minor_units"]!=f["amount_minor_units"]):
        issues.append("amount differs")
    if f.get("instruction_amount") and f.get("amount_minor_units")!=f["instruction_amount"]:
        issues.append("instruction amount differs")
    expected=f.get("expected_recipient")
    actual=f.get("recipient_identifier") if expected and "@" in expected else f.get("claimed_recipient_name")
    if expected and actual and expected.casefold()!=actual.casefold():
        issues.append("recipient differs")
    if f.get("instruction_recipient") and f.get("instruction_recipient")!=f.get("recipient_identifier"):
        issues.append("instruction recipient differs")
    if f.get("payment_purpose")=="donation" and f.get("investment_count"):
        issues.append("declared donation versus investment instruction")
    return issues


def language_model(f,key):
    text=text_of(f)
    if not text:
        return None,None,dict(missing="reviewed_text")
    label,p=infer(key,text)
    if key=="intent":
        return (label if p>=.28 else "UNKNOWN"),15,dict(uncalibrated_probability=p,
            declared_intent=f.get("intent"))
    if len(text.split())<2 or p<.55:
        label="REVIEW"
    return label,{"SCAM":80,"REVIEW":40,"LEGIT":12}[label],dict(uncalibrated_probability=p,
        urgency=f.get("urgency_count"),credential_requests=f.get("credentials_count"),
        threats=f.get("threat_count"),secrecy=f.get("secrecy_count"),remote=f.get("remote_access_count"))


def purpose(f,ctx):
    text=text_of(f) or f.get("payment_purpose","")
    info={}
    if ctx.signed is not None:
        key,content,signature=ctx.signed
        if key is not None and content and signature:
            try:
                key.verify(signature,content)
                info["signature_valid"]=True
            except InvalidSignature:
                info["signature_valid"]=False
    if not text or text=="unknown":
        return "UNSPECIFIED",35,info
    if contradictions(f) and ("refund" in text or f.get("payment_purpose")=="refund"):
        return "REFUND_MISMATCH",82,info
    if f.get("amount_mismatch") or (re.search(r"\b(tea|chai|coffee)\b",text) and f.get("amount_minor_units",0)>500000):
        return "PURPOSE_AMOUNT_MISMATCH",68,info
    label,p=infer("purpose",text)
    return (label if p>=.34 else "LOW_CLARITY"),(15 if p>=.34 else 35),dict(info,uncalibrated_probability=p)


def identity(f,ctx):
    name=f.get("expected_recipient") or f.get("claimed_recipient_name") or f.get("merchant")
    address=f.get("recipient_identifier")
    if not name or not address:
        return None,None,dict(missing="claimed_identity_or_address")
    name=unicodedata.normalize("NFKC",name).casefold()
    local=address.partition("@")[0].casefold()
    if (name,address) in ctx.aliases:
        return "MATCH",8,dict(alias_source=ctx.source)
    tokens=re.findall(r"\w+",name)
    parts=re.findall(r"[a-z0-9]+",local)
    flat="".join(tokens)
    mixed=bool(re.search(r"[\u0370-\u052f]",name) and re.search("[a-z]",name))
    digits=bool(re.search("[a-z][0-9][a-z]",local))
    ratio=SequenceMatcher(None,flat,"".join(parts)).ratio()
    overlap=len(set(tokens)&set(parts))/max(1,len(set(tokens)))
    label,p=infer("identity",[ratio,overlap,digits,mixed])
    if mixed or digits or re.search(r"helpdesk|claim|cashback|reward|refund|support",local):
        label="MISMATCH"
    elif len(tokens)>=2 and local==tokens[0][:3]+"".join(tokens[1:]):
        label="MATCH"
    elif ratio<.4 and overlap==0:
        label="MISMATCH"
    elif .55<ratio<.95 and overlap<1:
        label="MISMATCH"
    return label,78 if label=="MISMATCH" else 14,dict(similarity=round(ratio,3),overlap=overlap,
        substitution=digits,mixed_script=mixed,uncalibrated_probability=p,ownership_verified=False)


def reputation(ctx):
    r=ctx.reputation
    if not r or not r.get("trusted_source"):
        return None,None,dict(missing="authorized_reputation")
    if r.get("blacklisted") is True:
        return "BLACKLISTED",98,dict(explicit_listing=True)
    reports=r.get("reports")
    volume=r.get("successes")
    if reports is None or volume is None:
        return None,None,dict(missing="reports_or_volume")
    ratio=reports/max(1,r.get("transactions",volume))
    label,p=infer("reputation",[reports,ratio,volume,r.get("days",-1),r.get("resolved",0),r.get("velocity",-1)])
    active=reports-r.get("resolved",0)
    if active>=4: label="HIGH_RISK"
    elif active and ratio>.25 or r.get("dormant") and r.get("velocity",0)>10: label="SUSPICIOUS"
    elif reports and not active: label="TRUSTED"
    elif active==1 and volume>=1000: label="MOSTLY_TRUSTED"
    elif volume>=10 and reports==0: label="TRUSTED"
    elif not volume and not active: label="UNKNOWN"
    return label,dict(TRUSTED=10,MOSTLY_TRUSTED=20,SUSPICIOUS=66,HIGH_RISK=87,UNKNOWN=40)[label],dict(
        uncalibrated_probability=p,active_reports=active)


def risk_model(key,f,observations):
    if key=="risk":
        from .context_score import assess
        return assess(f,observations)
    values=[observations.get(k) for k in ("scam","contradiction","amount","new","identity","reputation","behavior","qr","debit")]
    if not any(v is not None for v in values[:-1]) or (
        all(v is None for i,v in enumerate(values[:8]) if i!=3) and values[3]==1):
        return None,None,dict(missing="independent_signals")
    prediction,p=infer(key,signals(values))
    if key=="risk":
        score=prediction
        label="CRITICAL" if score>=85 else "HIGH" if score>=70 else "MEDIUM" if score>=35 else "LOW"
    else:
        label=prediction
        score={"FRAUD":85,"REVIEW":45,"LEGIT":14}[label]
    if observations.get("contradiction")==1:
        score=max(85,score)
        if key=="fraud" and label=="LEGIT": label="REVIEW"
    if key=="fraud" and label=="LEGIT" and (observations.get("new")==1 or
            any((observations.get(k) or 0)>=.8 for k in ("scam","behavior","identity","reputation","qr"))):
        label,score="REVIEW",45
    return label,score,dict(uncalibrated_probability=p,missing_signals=values.count(None),
                            contradiction=observations.get("contradiction")==1)


def security(key,f,ctx):
    issues=contradictions(f)
    if key=="3.2":
        if not issues and not (f.get("intent") and f.get("requested_action") not in (None,"unknown")):
            return None,None,dict(missing="action_or_comparable_claims")
        return ("CONTRADICTION" if issues else "NO_CONTRADICTION"),(86 if issues else 15),dict(issues=issues)
    if key=="3.7":
        reasons=[w for w in f.get("parse_warnings",[]) if w!="UNKNOWN_PARAMETERS"]
        reasons+=issues
        if f.get("expected_recipient") and f.get("recipient_identifier"):
            if identity(f,ctx)[0]=="MISMATCH": reasons.append("identity mismatch")
        return ("QR_REVIEW" if reasons else "QR_PARSED"),(75 if reasons else 15),dict(issues=reasons[:10])
    if key=="3.8":
        host=f.get("hostname","")
        if not host:
            return None,None,dict(missing="hostname")
        flags=[k for k in ("ip_host","has_userinfo","unicode_host","punycode","known_shortener") if f.get(k)]
        if host.count(".")>=4: flags.append("deep subdomains")
        if re.search(r"[a-z][01][a-z]",host): flags.append("substitution")
        brand=f.get("organization")
        if brand and brand.casefold() not in host.split("."): flags.append("brand mismatch")
        return ("URL_REVIEW" if flags else "NO_LEXICAL_FLAG"),(60 if flags else 14),dict(issues=flags)
    if ctx.confirmation and any(f.get(k)!=v for k,v in ctx.confirmation.items() if f.get(k) is not None):
        return "CONFIRMATION_MISMATCH",92,{}
    if issues or f.get("conflicting_amount") or f.get("conflicting_status"):
        return "RECEIPT_INCONSISTENT",75,dict(issues=issues)
    required=("transaction_reference","amount_minor_units")
    if not ctx.confirmation or not all(f.get(k) and ctx.confirmation.get(k)==f[k] for k in required):
        return "PAYMENT_UNVERIFIED",40,dict(missing="trusted_confirmation_or_fields")
    return "RECEIPT_CONSISTENT",12,dict(confirmation_source=ctx.source)
