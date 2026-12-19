"""Review-only model contracts. No payment decision or aggregate assessment."""
from dataclasses import dataclass,field
from time import monotonic
from typing import Literal
from pydantic import Field, model_validator
from app.contracts.common import Contract, Ref
from app.contracts.model_output import ModelOutput
from app.processing.history import AuthorizedHistory
from app.processing.pipeline import for_model
from . import classifiers as clf
from .anomalies import graph_analysis, cluster, outlier
from .familiarity import familiarity, compare, isolation
from .training import models


@dataclass
class Support:
    """Internal only. Do not bind this to user payloads."""
    source: str="unavailable"
    sender: str|None=None
    history: AuthorizedHistory|None=None
    verified_empty: bool=False
    device_changed: bool|None=None
    location_changed: bool|None=None
    aliases: tuple=()
    reputation: dict|None=None
    confirmation: dict|None=None
    signed: tuple|None=None
    edges: tuple=()
    merchant: bool=False
    batch: tuple=()
    observations: dict=field(default_factory=dict)
    indicators: dict=field(default_factory=dict)

    def __post_init__(self):
        if self.verified_empty and self.history is not None:
            raise ValueError("Contradictory history")
        if self.source not in {"unavailable","synthetic_fixture","authorized_external"}:
            raise ValueError("Unknown provenance")
        if self.source=="unavailable" and any((self.history,self.verified_empty,self.reputation,self.edges,
                self.sender,self.device_changed is not None,self.location_changed is not None,self.merchant,
                self.batch,self.confirmation,self.aliases,self.observations,self.signed,self.indicators)):
            raise ValueError("Source needed")


class ReviewOutput(ModelOutput):
    """v3 extension supports dotted IDs and unknown confidence for uncalibrated scores."""
    model_id: str = Field(pattern=r"^(3\.(?:[1-9]|1[0-4])|risk|fraud|graph|cluster|account|history)$")
    algorithm: str
    classification: str|None
    missing_evidence: list[str]
    provenance: list[str]
    observations: dict

    @model_validator(mode="after")
    def consistent(self):
        if self.execution_status!="completed":
            return super().consistent()
        if (not self.classification or self.risk_score is None or self.risk_level=="unknown" or
                self.confidence is not None or self.error_code or self.evidence_sufficiency not in ("limited","sufficient")):
            raise ValueError("Invalid review output")
        return self


class Review(Contract):
    schema_version: Literal["3-review"]="3-review"
    request_id: Ref
    client_request_id: Ref
    status: Literal["partial"]="partial"
    assessment: None=None
    model_outputs: list[ReviewOutput]=Field(max_length=20)
    warnings: list[str]=Field(default_factory=lambda:["FUSION_PENDING","SYNTHETIC_BASELINES"])
    processing_time_ms:int


SPECS={
    "3.1":("Payment intent","TF-IDF + logistic regression"),
    "3.2":("Contradiction","context comparison"),
    "3.3":("Familiarity","random forest + NetworkX + MAD + isolation forest"),
    "3.4":("Amount anomaly","MAD + isolation forest"),
    "3.5":("Message","word and character TF-IDF + logistic regression"),
    "3.6":("Multilingual","character TF-IDF + logistic regression"),
    "3.7":("QR threat","URI consistency rules"),
    "3.8":("URL indicators","lexical checks"),
    "3.9":("Merchant identity","SequenceMatcher + random forest"),
    "3.10":("Behaviour","isolation forest + context"),
    "3.11":("Reputation","random forest + listing policy"),
    "3.12":("Receipt","claim comparison"),
    "3.13":("Purpose","TF-IDF + logistic regression + consistency"),
    "3.14":("Voice transcript","multilingual TF-IDF + context"),
    "graph":("Pattern discovery","NetworkX Louvain + paths"),
    "cluster":("Activity clusters","standard scaling + DBSCAN"),
    "account":("Account activity","isolation forest + temporal checks"),
    "history":("Analysis history","isolation forest + temporal checks"),
    "risk":("Provisional contribution","random forest regression + evidence groups"),
    "fraud":("Fraud prototype","random forest classification")}
REASONS={"3.2":"PAYMENT_INTENT_CONTRADICTION","3.4":"UNUSUAL_AMOUNT","3.7":"SUSPICIOUS_QR_CONTENT",
         "3.8":"SUSPICIOUS_URL","3.9":"RECIPIENT_IDENTITY_MISMATCH","3.12":"PAYMENT_CONFIRMATION_UNVERIFIED",
         "3.13":"PAYMENT_PURPOSE_MISMATCH"}


def observations(prepared):
    return {f.feature_name:getattr(f.feature_value,"values",f.feature_value)
            for f in prepared.extracted_features.features}


def evaluate(key,f,ctx,prior):
    if key=="3.3":
        return familiarity(f,ctx)
    if key=="3.4":
        amounts=f.get("amount_history",[])
        amount=f.get("amount_minor_units")
        stats=compare(amount,amounts)
        if not stats:
            return None,None,dict(missing="amount_and_baseline")
        stats.update(isolation([[v] for v in amounts],[amount]))
        unusual=stats["spike"] or stats.get("outlier",False)
        return ("ANOMALY" if unusual else "NORMAL"),(76 if unusual else 12),stats
    if key in ("3.2","3.7","3.8","3.12"):
        return clf.security(key,f,ctx)
    if key=="3.9": return clf.identity(f,ctx)
    if key=="3.11": return clf.reputation(ctx)
    if key=="3.13": return clf.purpose(f,ctx)
    if key in ("3.1","3.5","3.6","3.14"):
        label,score,details=clf.language_model(f,{"3.1":"intent","3.5":"message"}.get(key,"multilingual"))
        if key=="3.14" and (clf.contradictions(f) or f.get("credentials_count") and f.get("urgency_count")):
            return "TRANSCRIPT_WARNING",82,details
        return label,score,details
    if key=="graph": return graph_analysis(ctx.edges,ctx.merchant)
    if key=="cluster": return cluster(ctx.batch)
    if key in ("3.10","account","history"):
        name="behavior" if key=="3.10" else key
        if name in ctx.observations:
            return outlier(name,*ctx.observations[name])
        if name=="behavior" and ctx.history:
            stats=prior["3.3"].observations if "3.3" in prior else familiarity(f,ctx)[2]
            if "prior_count" in stats and stats["prior_count"]>0:
                odd=stats["pattern_status"]=="UNFAMILIAR_PATTERN"
                return ("ANOMALY" if odd else "NORMAL"),(72 if odd else 15),stats
        return None,None,dict(missing=name+"_history")
    if key in ("risk","fraud"):
        indicators=dict(ctx.indicators)
        for k,field_name in [("3.5","scam"),("3.4","amount"),("3.9","identity"),("3.11","reputation"),
                             ("3.10","behavior"),("3.7","qr")]:
            if k in prior and prior[k].risk_score is not None:
                indicators[field_name]=prior[k].risk_score/100
        if "3.3" in prior and prior["3.3"].classification:
            indicators["new"]=prior["3.3"].risk_score/100
        if clf.contradictions(f): indicators["contradiction"]=1
        if f.get("requested_action") in clf.DEBIT: indicators["debit"]=1
        if key=="risk":
            from .context_score import enrich
            enrich(f,indicators,prior,clf.text_of(f))
        return clf.risk_model(key,f,indicators)
    raise KeyError(key)


@dataclass(frozen=True)
class Engine:
    model_id: str

    def predict(self,prepared,support=None,prior=None):
        start=monotonic()
        ctx=support or Support()
        key=self.model_id
        name,algorithm=SPECS[key]
        f=observations(prepared)
        projection=for_model(prepared,key) if key.startswith("3.") else None
        skip=(projection is not None and not projection["applicable"]) or (
            key=="3.8" and "url_text" not in f or key in ("3.5","3.6") and not f.get("normalized_text"))
        label=score=error=None
        details={}
        try:
            if not skip:
                label,score,details=evaluate(key,f,ctx,prior or {})
        except Exception:
            error="MODEL_EXECUTION_FAILED"
        status="skipped" if skip else "failed" if error else "insufficient_evidence" if score is None else "completed"
        level="unknown" if score is None else "critical" if score>=90 else "high" if score>=70 else "medium" if score>=35 else "low"
        if key=="risk" and label:
            level=label.lower()
        reasons=[]
        if status=="insufficient_evidence": reasons.append("INSUFFICIENT_EVIDENCE")
        if status=="completed":
            if key in REASONS and score>=40: reasons.append(REASONS[key])
            if details.get("spike"): reasons.append("UNUSUAL_AMOUNT")
            if label=="UNFAMILIAR": reasons.append("UNKNOWN_RECIPIENT")
            if details.get("credential_requests"): reasons.append("CREDENTIAL_REQUEST")
            if details.get("urgency"): reasons.append("SUSPICIOUS_URGENCY")
            if details.get("secrecy"): reasons.append("SECRECY_REQUEST")
        refs=sorted({v.source_reference for v in (projection["features"].values() if projection else prepared.extracted_features.features)})
        sources={e.source_type for e in prepared.available_evidence if e.evidence_id in refs}
        if ctx.source!="unavailable":sources.add(ctx.source)
        missing=[details["missing"]] if "missing" in details else []
        return ReviewOutput(model_id=key,model_name=name,model_version="3.0",algorithm=algorithm,
            classification=label,execution_status=status,risk_score=score,confidence=None,risk_level=level,
            evidence_sufficiency="limited" if score is not None else "insufficient" if not skip else "unknown",
            evidence_references=refs if not skip else [],reason_codes=list(dict.fromkeys(reasons)),error_code=error,
            execution_time_ms=int((monotonic()-start)*1000),observations=details,missing_evidence=missing,
            provenance=sorted(sources),warnings=["PROTOTYPE_UNCALIBRATED"] if score is not None else [])


ENGINES={key:Engine(key) for key in SPECS}


def run(prepared,support=None,checkpoint=lambda:None):
    results={}
    for key,engine in ENGINES.items():
        checkpoint()
        try:
            results[key]=engine.predict(prepared,support,results)
        except Exception:
            results[key]=ReviewOutput(model_id=key,model_name=SPECS[key][0],model_version="3.0",
                algorithm=SPECS[key][1],execution_status="failed",classification=None,risk_score=None,
                confidence=None,risk_level="unknown",evidence_sufficiency="insufficient",
                evidence_references=[],reason_codes=[],error_code="MODEL_EXECUTION_FAILED",
                execution_time_ms=0,observations={},missing_evidence=[],provenance=[],warnings=[])
    checkpoint()
    return list(results.values())
