"""Optional in-process evidence supplied after authorization. Never read from HTTP."""
from typing import Literal
from pydantic import Field, StrictBool, model_validator
from app.contracts.common import Contract, Instant, Money, Ref
from app.contracts.inputs import Upi
from app.contracts.enums import Channel


class Event(Contract):
    when: Instant
    recipient: Upi
    amount_minor_units: Money
    channel: Channel
    successful: StrictBool | None = None
    action: Ref | None = None
    purpose: Ref | None = None


class AuthorizedHistory(Contract):
    evidence_reference: Ref
    source: Literal["authorized_external","synthetic_fixture"]
    events: list[Event] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def chronological(self):
        if any(a.when>b.when for a,b in zip(self.events,self.events[1:])):
            raise ValueError("Events out of order")
        return self

    def observations(self, data, captured):
        if captured and captured<self.events[-1].when:
            raise ValueError("Future event")
        amount = data.get("amount_minor_units")
        address = data.get("recipient_identifier")
        matches = [e for e in self.events if e.recipient==address]
        amounts = [e.amount_minor_units for e in self.events]
        result = dict(history=True, amount_history=amounts, sample_count=len(amounts),
                      sequence_number=len(amounts)+1, sequence_amounts=amounts,
                      user_history_available=True)
        if address:
            result.update(prior_count=len(matches),recipient_history_available=bool(matches),
                          repeat_count=sum(e.amount_minor_units==amount for e in matches) if amount else None)
        if matches:
            result.update(first_seen=matches[0].when.isoformat(),last_seen=matches[-1].when.isoformat())
            if all(e.successful is not None for e in matches):
                result["successful_count"] = sum(e.successful for e in matches)
        if captured:
            result["event_gap"] = int((captured-self.events[-1].when).total_seconds())
        for key,attr,current in [("recipient_changes","recipient",address),("channel_changes","channel",data["source"]),
                                 ("action_changes","action",data.get("requested_action")),("purpose_changes","purpose",data.get("payment_purpose"))]:
            series = [getattr(e,attr) for e in self.events]+[current]
            if all(v and v!="unknown" for v in series):
                result[key] = sum(a!=b for a,b in zip(series,series[1:]))
        return result
