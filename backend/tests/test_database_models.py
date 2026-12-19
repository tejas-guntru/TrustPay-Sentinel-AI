from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from app.database.models import (
    User,
    AnalysisSession,
    ScamEvent,
    GraphEdge,
    Evidence,
    ModelResult,
    RecipientInteraction,
    AuditLog,
    FraudReport,
)
from app.database.session import transaction


@pytest.mark.parametrize(
    "case",
    [
        "duplicate",
        "orphan",
        "status",
        "score",
        "confidence",
        "duration",
        "failed",
        "skipped",
        "insufficient_evidence",
        "hash",
        "size",
        "signed",
        "audit",
        "submission",
    ],
)
def test_invalid(migrated, ids, case):
    a, b, s, t = ids
    if case == "duplicate":
        row = User(id=a)
    elif case in ("orphan", "status"):
        row = AnalysisSession(
            user_id=uuid4() if case == "orphan" else a,
            session_type="refund",
            status="pending" if case == "orphan" else "bad",
            request_id=uuid4(),
        )
    elif case in ("hash", "size", "signed"):
        row = Evidence(
            analysis_session_id=s,
            evidence_type="invoice",
            storage_reference="object?signature=test" if case == "signed" else "object",
            integrity_status="unknown",
            sha256_hash="z" * 64 if case == "hash" else None,
            file_size_bytes=-1 if case == "size" else 0,
        )
    elif case == "audit":
        row = AuditLog(
            actor_user_id=a,
            entity_id=s,
            entity_type="session",
            action="created",
            request_id=uuid4(),
            sanitized_metadata={"body": {"private": "marker"}},
        )
    elif case == "submission":
        row = FraudReport(
            user_id=a,
            analysis_session_id=s,
            report_type="refund",
            sanitized_summary="fixture",
            report_status="externally_submitted",
        )
    else:
        row = ModelResult(
            analysis_session_id=s,
            model_name="synthetic",
            model_version="fixture",
            execution_status=(
                case
                if case in {"failed", "skipped", "insufficient_evidence"}
                else "completed"
            ),
            risk_score=101 if case == "score" else 0,
            confidence=-1 if case == "confidence" else 1,
            execution_time_ms=-1 if case == "duration" else 0,
        )
    with pytest.raises((StatementError, ValueError)):
        with transaction(migrated) as db:
            db.add(row)


@pytest.mark.parametrize("amount", [-1, 1.5, True, "15050", 2**63])
def test_money(migrated, ids, amount):
    a, _, s, _ = ids
    with pytest.raises(ValueError):
        with transaction(migrated) as db:
            db.add(
                RecipientInteraction(
                    user_id=a,
                    analysis_session_id=s,
                    recipient_id=uuid4(),
                    amount_minor_units=amount,
                )
            )


def test_graph(migrated, ids):
    a, b, s, t = ids
    with transaction(migrated) as db:
        events = [
            ScamEvent(
                user_id=u,
                analysis_session_id=key,
                event_type="message_received",
                channel="sms",
                event_data={},
            )
            for u, key in [(a, s), (a, s), (b, t)]
        ]
        db.add_all(events)
        db.flush()
        x, y, z = [e.id for e in events]

    def edge(src, dst, strength=1):
        with transaction(migrated) as db:
            db.add(
                GraphEdge(
                    user_id=a,
                    source_event_id=src,
                    target_event_id=dst,
                    relationship_strength=strength,
                    relationship_type="shared_indicator",
                )
            )

    for args in [(x, z), (x, x), (x, y, 1.1)]:
        with pytest.raises(IntegrityError):
            edge(*args)
    edge(x, y)
    with pytest.raises(IntegrityError):
        edge(y, x)
    with transaction(migrated) as db:
        assert db.get(ScamEvent, min(x, y)).outgoing_edges[0].target_event_id == max(
            x, y
        )


def test_wrong_session_owner(migrated, ids):
    a, _, _, t = ids
    with pytest.raises(IntegrityError):
        with transaction(migrated) as db:
            db.add(
                ScamEvent(
                    user_id=a,
                    analysis_session_id=t,
                    event_type="message_received",
                    channel="sms",
                    event_data={},
                )
            )
