"""Synthetic input examples only. No user or bank records."""
from datetime import datetime, timedelta, timezone
from time import perf_counter
from app.contracts.inputs import InputEnvelope
from app.processing.history import AuthorizedHistory, Event
from app.processing.pipeline import process
from .runner import Support, ENGINES
from .training import models
from .familiarity import SYNTHETIC_TEMPLATE

NOW=datetime(2026,12,18,20,tzinfo=timezone(timedelta(hours=5,minutes=30)))


def prepare(kind="manual_payment",payload=None,context=None,at=NOW,history=None):
    data=dict(input_type=kind,input_source="manual",client_version="0.2.0",language=(payload or {}).get("language","en"),
        captured_at=at,schema_version="1.0",client_request_id="synthetic-demo",
        context=dict(source="manual",**(context or {})),payload=payload or
        dict(upi_id="demo@example",amount_minor_units=45000,currency="INR",intent="send"))
    return process(InputEnvelope.model_validate(data),history=history)


def scenario(index):
    recipient="shop@demo" if index in (74,77,79) else "friend@demo"
    now=NOW.replace(day=1) if index==73 else NOW.replace(hour=1) if index==78 else NOW
    amounts=[45000]*8
    times=[now-timedelta(days=7*i) for i in range(8,0,-1)]
    current=45000
    if index==71:
        amounts=[30000,41000,60000,49000,45000,42000]
        times=times[-6:]
    if index==73:
        amounts=[1200000]*5
        current=1200000
        times=[now.replace(month=m) for m in range(7,12)]
    if index==75: current*=20
    if index==77: times=[now-timedelta(days=240+7*i) for i in reversed(range(8))]
    if index==79: times=[now-timedelta(minutes=10)]
    events=[Event(when=t,recipient=recipient,amount_minor_units=v,successful=True,
                  action="send",channel="manual") for t,v in zip(times,amounts)]
    history=None if index in (72,78,80,0) else AuthorizedHistory(source="synthetic_fixture",
                 evidence_reference="synthetic-events",events=events)
    support=Support(source="synthetic_fixture",sender="sender@demo",history=history,
                    verified_empty=index in (72,78),device_changed=True if index==78 else None)
    payload=dict(upi_id=recipient,amount_minor_units=current,currency="INR",intent="send")
    if index==80:payload["note"]=SYNTHETIC_TEMPLATE
    return prepare(payload=payload,context=dict(requested_action="approve_collect" if index==76 else "send",
        payment_purpose="other",purpose_description="rent" if index==73 else None),
        at=now,history=history),support


def cases():
    for i,label in [(71,"Weekly transfer"),(75,"Twenty-fold increase"),(76,"Unexpected collect")]:
        yield label,"3.3",*scenario(i)
    yield "Refund message","3.6",prepare("scam_message",dict(sanitized_text="వెంటనే రీఫండ్ కోసం డబ్బు పంపండి",
        source_channel="manual",language="te")),None
    yield "Swapped QR","3.7",prepare("qr_code",dict(decoded_content="upi://pay?pa=person@demo&am=350"),
        dict(expected_recipient="Example Bakery")),None
    yield "Receipt amount mismatch","3.12",prepare("screenshot",dict(
        sanitized_extracted_text="Payment successful INR 500",evidence_reference="synthetic"),
        dict(expected_amount_minor_units=90000)),None
    for merchant in (False,True):
        yield ("Merchant hub" if merchant else "Personal collector"),"graph",prepare(),Support(
            source="synthetic_fixture",edges=tuple((str(i),"hub",25000,i,None) for i in range(35)),merchant=merchant)
    yield "Cold start","3.3",*scenario(0)


if __name__=="__main__":
    print("SYNTHETIC DEMO | Uncalibrated contributions | No payment verdict")
    models()
    for title,key,prepared,support in cases():
        start=perf_counter()
        result=ENGINES[key].predict(prepared,support)
        print(title,result.model_name,result.classification or result.execution_status.value,
            result.risk_score,result.evidence_sufficiency.value,[r.value for r in result.reason_codes],
            result.observations.get("explanation",""),round((perf_counter()-start)*1000,2),"ms")
