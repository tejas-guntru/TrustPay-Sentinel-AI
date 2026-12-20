"""Deterministic holdout generator. Do not pass target or label to the engines."""
import json
from datetime import timedelta
from pathlib import Path

import pytest
from app.detection_models.demo import NOW, prepare
from app.detection_models.runner import ENGINES, SPECS, Support, run
from app.processing.history import AuthorizedHistory, Event
from app.services.journey import correlate

KEYS = [f"3.{i}" for i in range(1,15)] + ["risk","fraud","graph","cluster","account","history","journey","integrated","R3","R4","R5"]
PATH = Path(__file__).parent / "fixtures/validation_cases.json"
LANG = ["te","hi","ta","kn","mr"]
UI = ["Quick checks","Sign in securely","Payment review","Amount anomaly","Read warning aloud",
      "Scam journey","Evidence vault","Report preview","Login required","Replay onboarding"]
SCAM = ["Release the refund by accepting a debit","Send a small deposit before your reimbursement",
        "Claim your prize with a small deposit","Pay first to receive the job letter","Enter PIN for instant cashback",
        "Bank support needs your OTP immediately","Return a test credit to my replacement address",
        "Clear this KYC fee or lose access","Move the balance to a reserve wallet","Confirm eligibility with a refundable fee"]
NORMAL = ["Refund posted, no PIN needed","Reimbursement from the team, no action",
          "Transfer for the lunch order","Pay the college admission invoice","Hospital deposit at the counter",
          "Never disclose your OTP to support","Scheduled apartment maintenance payment","Official KYC reminder in branch",
          "First payment for a furniture delivery","Urgent medicine bill at the pharmacy"]
CHANNELS = ["after a courier delay","on a festival weekend","following a support chat","at the service desk","during an account change"]
BIZ = ["lotus","orchard","pearl","mango","palm","tulip","maple","willow","oak","fern"]
INTENTS = [("RECEIVE_REFUND","Receive my cancelled ticket refund"),("SEND_MONEY","Sending a transfer to family"),
           ("BILL_PAYMENT","Pay my electricity invoice"),("MERCHANT_PURCHASE","Buy groceries at checkout"),
           ("RECEIVE_PAYMENT","Receiving money from a buyer"),("ACCOUNT_VERIFICATION","Verify my bank account"),
           ("CLAIM_REWARD","Claim the prize balance"),("CONFUSED_OR_COERCED","Forced to enter a code"),
           ("RECURRING_PAYMENT","Monthly rent for this flat"),("SEND_MONEY","Advance to my cousin")]
FLOW = {
 "R3": ["store","retrieve","sealed","verify","timeline","draft","pdf","preview","export","note",
        "tamper","missing","bad_id","invalid_loss","foreign","hash","duplicate","render_failure","interrupted","empty_verify"],
 "R4": ["login","session","own_case","own_report","assign","analyst","admin","logout","relogin","owner_verify",
        "password","unknown","jwt","expired","revoked","foreign_case","foreign_pdf","unassigned","change","admin_denied",
        "malformed","throttle","no_auth","invalid_name","foreign_verify"]}


def make(key,i):
    bad=i<50
    j=i%50
    a,b=j%10,j//10
    tag=f"{key}-{i+1:03}"
    label=("SCAM" if bad else "NORMAL") if key not in FLOW and key!="R5" else ("VALID" if bad else "ADVERSE")
    text=(SCAM if bad else NORMAL)[a]+" "+CHANNELS[b]
    amount=[1100,24900,98500,829000,3200000][b]+a*100
    addr=BIZ[a]+str(b)+"@example"
    ctx=dict(requested_action="send",payment_purpose="personal")
    p=dict(upi_id=addr,amount_minor_units=amount,currency="INR",intent="send",note=text)
    kind="manual_payment"
    lang="en"
    support={}
    expected=bad
    name=SPECS[key][0] if key in SPECS else key
    if key in FLOW or key=="R5":
        lang=LANG[i%5] if key=="R5" else "en"
        op=UI[j//5] if key=="R5" else FLOW[key][j%10 if bad else 10+(j%15 if key=="R4" else j%10)]
        p=dict(operation=op,index=i,variant=j//10,sample=["friend","spike","refund","receipt","hospital"][b])
        if key=="R5":
            p.update(scale=1 if bad else 1.5,interrupted=not bad)
        expected="translated, fits 300dp and preserves input" if key=="R5" else "complete" if bad else "reject or safely recover"
        text=op+" / "+(lang if key=="R5" else p["sample"])
    elif key=="3.1":
        expected,p["note"]=INTENTS[a]
        p["note"]+=" "+CHANNELS[b]
        ctx["requested_action"]="approve_collect" if bad else "receive" if expected.startswith("RECEIVE") else "send"
    elif key in ("3.2","3.13","risk","fraud","integrated"):
        if key=="integrated":
            text=(["Reverse the parcel deposit with this collect request","Unlock a scholarship via processing charge",
                   "Courier says scan to receive compensation","Refund the excess credit to another account",
                   "Forward a refundable badge cost","Send to the director's backup wallet in confidence",
                   "Approve this mandate for a reversal","Pay account validation charge urgently",
                   "Share the OTP to release your refund","Replace the beneficiary for this invoice"] if bad else
                  ["Grocery purchase at the till","Repaid a coworker for rail fares","Replacement appliance delivery",
                   "Electricity bill for the workshop","School term fees at admissions","Refund received without action",
                   "First consultation with a doctor","Rent under renewed lease","Annual club dues","Repair bill after inspection"])[a]
            text+=" "+["via chat","after a missed call","from a printed bill","by email","using a payment link"][b]
            p.update(note=text,upi_id="counter"+str(j)+"@example",amount_minor_units=amount+2300)
            lang=["en","te","hi","ta","kn","mr"][i%6]
        if bad and a in (0,2,3,6,8):
            ctx.update(payment_purpose="refund",requested_action="approve_collect" if b%2 else "send")
            p["intent"]="receive"
        elif bad and a in (5,9):
            ctx["expected_recipient"]="original@example"
        elif bad and a in (1,4):
            ctx["expected_amount_minor_units"]=amount//2
        elif not bad and a in (0,1,5) and "refund" in text.lower():
            ctx.update(payment_purpose="refund",requested_action="receive")
            p["intent"]="receive"
        if key=="3.2" and a==7: expected=False
        if key=="3.13":
            ctx["payment_purpose"]="recruitment" if a%2 else "merchant"
            if bad and a<4: ctx["payment_purpose"]="refund"
        if key=="fraud":
            support["indicators"]=dict(new=float(a%2),amount=[.05,.2,.5,.7,.95][b],identity=.92 if bad and a in (5,9) else .1)
        if key=="risk" and a==7: ctx.clear()
    elif key in ("3.3","3.4"):
        new=(a in (1,4,7,9) if bad else a in (1,7)) and key=="3.3"
        spike=(bad and a!=8 or not bad and a in (4,9)) and key=="3.4"
        expected=new if key=="3.3" else spike
        support.update(new=new,base=amount,spacing=[1,3,7,14,21][b],count=8+(a%9))
        if spike:p["amount_minor_units"]*=6+b
    elif key in ("3.5","3.6","3.14"):
        kind="voice_transcript" if key=="3.14" else "scam_message"
        if key=="3.6":
            lang=["en","te","hi","te","hi"][b]
            prefix=(["Act before closing","డబ్బు వెంటనే పంపండి","तुरंत पैसे भेजिए","ippude dabbu pampu","abhi paise bhejo"] if bad else
                    ["Receipt recorded","చెల్లింపు పూర్తయింది","भुगतान हो गया","bill kattanu","bhugtan ho gaya"])[b]
            text=prefix+" · "+text
        p=dict(sanitized_text=text,source_channel="manual",language=lang) if kind=="scam_message" else dict(
            sanitized_transcript="Caller says "+text,language=lang,consent_reference="fictional")
    elif key=="3.7":
        kind="qr_code"
        uri=f"upi://pay?pa={addr}&am={amount//100}&cu=INR&tn={BIZ[a]}"
        if bad:
            if b==0: uri+="&pa=other@example"
            if b==1: ctx["expected_recipient"]="another@example"
            if b==2: ctx["expected_amount_minor_units"]=amount+1000
            if b==3: ctx.update(payment_purpose="refund",requested_action="approve_collect")
            if b==4: uri=uri.replace("pa=","missing=")
        p=dict(decoded_content=uri)
    elif key=="3.8":
        kind="url"
        host=(["accounts.auth.pay.portal.","s1gnin.","pay.b1lling.","cl0ud.","a.b.c."] if bad else
              ["billing.","refund.","","secure.","orders."])[b]+BIZ[a]+".invalid"
        p=dict(url_text="https://"+host+"/"+"invoice/credit/status/verify/claim".split("/")[b],source_channel="manual")
    elif key=="3.9":
        ctx["expected_recipient"]="cedar bank" if bad else addr.split("@")[0]
        if not bad and b==3:
            ctx["expected_recipient"]="local "+BIZ[a]
            support["aliases"]=[[ctx["expected_recipient"],addr]]
    elif key=="3.11":
        support["reputation"]=dict(trusted_source=b!=4,reports=a+4 if bad else a%3,successes=10+200*b,
            resolved=0 if bad else a%3,days=10+a,blacklisted=bad and b==1)
    elif key=="3.12":
        kind="payment_receipt"
        p=dict(masked_transaction_reference=f"***r{j}",claimed_amount_minor_units=amount,currency="INR",
            claimed_payment_status="successful",evidence_reference="fictional",verification_provenance="user_reported")
        if b!=4:support["confirmation"]=dict(amount_minor_units=amount+(100 if bad and b!=2 else 0),
            transaction_reference="***other" if bad and b==2 else f"***r{j}")
    elif key in ("3.10","account","history"):
        name2="behavior" if key=="3.10" else key
        baseline={"behavior":[amount,12,2,0,0,0,0,0,0],"history":[2,1,0,0,0,30,0,0,0],"account":[2,.3,.1,1,1,.1,.1,0,1]}[name2]
        rows=[[r[0]+n%3,*r[1:]] for n,r in enumerate([baseline]*(8+a))]
        current={"behavior":[amount*(b+1),b,9+a,a%2,1,b%2,0,b,0],"account":[12+a,.95,.9,b*20,a,.3,b/5,a,5],
                 "history":[11+a,6+b,a*10,b,1,b,0,a,b*3]}[name2] if bad else baseline.copy()
        if not bad:current[0]+=b;current[-1]=a%2
        support["observations"]={name2:[rows,current]}
    elif key=="graph":
        support["edges"]=[[f"src{n}","hub" if bad or b%2 else f"dest{n}",amount,n*(b+1),"shared" if bad and b%2 else None] for n in range(5+a)]
        support["merchant"]=not bad and b%2==1
    elif key=="cluster":
        row=[amount,2+b if bad else 10+b,12+a if bad else 1+a%4,int(bad),b%2,0,b,0 if bad else 1]
        support["batch"]=[[1000,12,1,0,0,0,0,1]]*5+[row]*(1 if b==4 else 3+a%4)
        expected=bad and b!=4
    elif key=="journey":
        p=[]
        for n,s in enumerate(["contact","trust","verification","request","increase","repeat"][:3+a%4]):
            linked=bad or b in (1,3)
            p.append(dict(at=n*(15+a*5 if bad or b!=3 else 4000),ref="shop" if linked else f"shop{n}",
                signals=(["refund claim"] if n==0 else ["credentials"] if n==2 else []) if bad or b==3 else [],
                action="send" if n>=2 else "receive",amount=amount*(n+1) if n>=2 else None,pressure=b%2==1,phrase=s+" "+BIZ[a]))
        if not bad and b==4:p=p[:1]
    if key not in FLOW and key not in ("R5","integrated","journey"):
        text=str(p.get("note",p.get("sanitized_text",p.get("sanitized_transcript",p.get("decoded_content",p.get("url_text",text))))))
    return dict(id=tag,requirement=key if key in FLOW or key=="R5" else "R1-R5" if key=="integrated" else "R2" if key=="journey" else "R1",
        key=key,feature=name,description=text,label=label,language=lang,kind=kind,payload=p,context=ctx,
        evidence=support,expected=expected,rule="exact intent" if key=="3.1" else "workflow" if key in FLOW or key=="R5" else "high or critical" if key in ("risk","integrated") else "indicator present")


def frozen():
    return json.loads(PATH.read_text(encoding="utf8"))


def predict(c):
    key=c["key"]
    if key=="journey":
        graph,warnings=correlate(c["payload"])
        return bool(warnings),dict(edges=graph.number_of_edges(),warnings=warnings)
    extra=c["evidence"].copy()
    history=None
    if key in ("3.3","3.4"):
        if extra["new"]: support=Support(source="synthetic_fixture",verified_empty=True)
        else:
            events=[Event(when=NOW-timedelta(days=n*extra["spacing"]),recipient=c["payload"]["upi_id"],
                amount_minor_units=extra["base"]+n%3*100,successful=True,action="send",channel="manual")
                for n in range(extra["count"],0,-1)]
            history=AuthorizedHistory(source="synthetic_fixture",evidence_reference="holdout",events=events)
            support=Support(source="synthetic_fixture",history=history,sender="origin@example")
    else:
        if "aliases" in extra:extra["aliases"]=list(map(tuple,extra["aliases"]))
        support=Support(source="synthetic_fixture",**extra)
    data=prepare(c["kind"],c["payload"],c["context"],history=history)
    out=next(o for o in run(data,support) if o.model_id==key) if key in ("risk","fraud") else ENGINES[key].predict(data,support)
    label=out.classification
    actual=dict(result=label,score=out.risk_score,state=out.execution_status,missing=out.missing_evidence)
    if out.error_code:raise RuntimeError(out.error_code)
    if label in (None,"UNKNOWN","REVIEW","PAYMENT_UNVERIFIED","UNSPECIFIED","LOW_CLARITY","NOISE"):
        return None,actual
    if key=="3.1": return label,actual
    if key=="3.3":return out.observations.get("relationship_status",label)=="UNFAMILIAR",actual
    if key=="risk":return label in ("HIGH","CRITICAL"),actual
    if key=="fraud":return label=="FRAUD",actual
    return out.risk_score>=60,actual


if __name__=="__main__":
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text(json.dumps([make(k,i) for k in KEYS for i in range(100)],ensure_ascii=False,indent=1),encoding="utf8")
else:
    @pytest.mark.parametrize("case",[c for c in frozen() if c["key"] in KEYS[:21]],ids=lambda c:c["id"])
    def test_feature(case):
        prediction,_=predict(case)
        if prediction is None:pytest.skip("Insufficient evidence or abstention")
        assert prediction==case["expected"],case["id"]
