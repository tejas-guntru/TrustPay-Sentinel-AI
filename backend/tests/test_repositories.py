"""All outputs here are synthetic fixtures. No detection code runs."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.database.models import (
    User,
    ScamEvent,
    ExtractedFeature,
    Intervention,
    UserDecision,
    Evidence,
    FraudReport,
    AuditLog,
    Consent,
)
from app.database.base import utcnow
from app.database.session import transaction
from app.database.repositories.analysis_repository import AnalysisRepository
from app.database.repositories.recipient_repository import RecipientRepository
from app.database.repositories.model_repository import ModelRepository


def assessment(version):
    return dict(
        assessment_version=version,
        final_risk_score=71,
        confidence=0.7,
        risk_level="high",
        evidence_sufficiency="synthetic fixture",
        reason_codes=["FIXTURE"],
        explanation="Synthetic fixture",
        recommended_action="verify_recipient",
        fusion_engine_version="synthetic-fixture",
    )


def test_refund_persistence(migrated, settings):
    with transaction(migrated) as db:
        user = User(display_name="Synthetic user")
        db.add(user)
        db.flush()
        owner = user.id
        analyses = AnalysisRepository(db)
        session = analyses.create(owner, "synthetic_refund")
        sid = session.id
        inp = analyses.add_input(
            owner,
            sid,
            "manual_payment",
            "manual",
            {"intent": "refund", "currency": "INR", "amount_minor_units": 15050},
        )
        recipients = RecipientRepository(db, settings)
        rid = recipients.get_or_create("fixture@invalid", "upi_id")
        assert recipients.get_or_create("FIXTURE@invalid", "upi_id") == rid
        recipients.record(
            owner, sid, rid, "payment_request", 15050, "requested", "user_reported"
        )
        db.add(
            ExtractedFeature(
                input_record_id=inp.id,
                feature_name="payment_intent",
                feature_value="refund",
                feature_type="categorical",
                extraction_method="synthetic",
                extractor_version="fixture",
            )
        )
        models = ModelRepository(db)
        models.save_result(
            owner,
            sid,
            model_name="synthetic fixture",
            model_version="fixture",
            execution_status="completed",
            risk_score=70,
            confidence=0.6,
            risk_level="high",
        )
        db.add(
            ScamEvent(
                analysis_session_id=sid,
                user_id=owner,
                recipient_id=rid,
                event_type="payment_requested",
                channel="manual",
                event_data={"intent": "refund"},
            )
        )
        risk = models.save_assessment(owner, sid, **assessment(1))
        models.save_assessment(owner, sid, **assessment(2))
        warning = Intervention(
            analysis_session_id=sid,
            risk_assessment_id=risk.id,
            intervention_type="contextual_warning",
            warning_message="Synthetic refund warning",
        )
        db.add(warning)
        db.flush()
        db.add_all(
            [
                UserDecision(
                    analysis_session_id=sid,
                    user_id=owner,
                    intervention_id=warning.id,
                    decision_type="cancel",
                ),
                Evidence(
                    analysis_session_id=sid,
                    evidence_type="message",
                    storage_reference="fixture",
                    integrity_status="unverified",
                    sha256_hash="a" * 64,
                ),
                FraudReport(
                    analysis_session_id=sid,
                    user_id=owner,
                    report_type="refund",
                    sanitized_summary="Synthetic refund",
                ),
                AuditLog(
                    actor_user_id=owner,
                    request_id=session.request_id,
                    action="created",
                    entity_type="session",
                    entity_id=sid,
                    sanitized_metadata={"synthetic": True},
                ),
                Consent(
                    user_id=owner,
                    consent_type="message_analysis",
                    consent_status="granted",
                    policy_version="fixture",
                    granted_at=utcnow(),
                ),
            ]
        )
        analyses.update_status(owner, sid, "completed")

    with transaction(migrated) as db:
        repo = AnalysisRepository(db)
        row = repo.get(owner, sid)
        assert (
            repo.history(owner) == [row]
            and row.completed_at.utcoffset().total_seconds() == 0
        )
        assert row.input_records[0].normalized_data["amount_minor_units"] == 15050
        assert row.input_records[0].extracted_features[0].feature_value == "refund"
        assert (
            row.scam_events[0].recipient_id
            == rid
            == row.recipient_interactions[0].recipient_id
        )
        assert (
            row.risk_assessments
            and row.interventions[0].id == row.user_decisions[0].intervention_id
        )
        assert row.evidence_records[0].storage_reference == "fixture"
        assert row.fraud_reports[0].report_status == "draft"
        assert db.get(User, owner).audit_logs[0].entity_id == sid
        assert db.get(User, owner).user_consents[0].policy_version == "fixture"
        models = ModelRepository(db)
        assert models.results(owner, sid)[0].model_name == "synthetic fixture"
        versions = models.assessments(owner, sid)
        assert [r.assessment_version for r in versions] == [1, 2]
        assert versions[0].interventions == row.interventions
        recipients = RecipientRepository(db, settings)
        assert recipients.history(owner, rid)[0].amount_minor_units == 15050
        assert recipients.familiarity(owner, rid)["provider_confirmed_payments"] == 0
    with pytest.raises(IntegrityError):
        with transaction(migrated) as db:
            db.delete(db.get(User, owner))


def test_scope(migrated, ids, settings):
    a, b, s, t = ids
    with transaction(migrated) as db:
        repo = AnalysisRepository(db)
        models = ModelRepository(db)
        directory = RecipientRepository(db, settings)
        rid = directory.get_or_create("fixture@invalid", "upi_id")
        directory.record(a, s, rid, "payment_request", 10, "requested", "user_reported")
        assert directory.history(b, rid) == []
        assert [item.id for item in repo.history(b)] == [t]
        for operation in (
            repo.get,
            models.results,
            models.assessments,
            models.save_result,
            models.save_assessment,
        ):
            with pytest.raises(LookupError):
                operation(b, s)
        with pytest.raises(LookupError):
            directory.record(
                b, s, rid, "payment_request", 10, "requested", "user_reported"
            )
        with pytest.raises(ValueError):
            repo.add_input(a, s, "sms", "manual", {"otp": "private-marker"})
        with pytest.raises(ValueError):
            repo.add_input(
                a, s, "manual_payment", "manual", {"amount_minor_units": 1.5}
            )


def test_provider_claim(migrated, ids, settings):
    a, _, s, _ = ids
    with pytest.raises(IntegrityError):
        with transaction(migrated) as db:
            repo = RecipientRepository(db, settings)
            rid = repo.get_or_create("fixture@invalid", "upi_id")
            repo.record(
                a, s, rid, "confirmed_payment", 15050, "confirmed", "user_reported"
            )


def test_duplicate_version(migrated, ids):
    a, _, s, _ = ids
    with pytest.raises(IntegrityError):
        with transaction(migrated) as db:
            repo = ModelRepository(db)
            repo.save_assessment(a, s, **assessment(1))
            repo.save_assessment(a, s, **assessment(1))


def test_key_required(migrated, settings):
    settings.recipient_hmac_key = None
    with transaction(migrated) as db:
        with pytest.raises(ValueError):
            RecipientRepository(db, settings).get_or_create("fixture@invalid", "upi_id")


def test_evidence_scope(migrated, ids):
    a, b, s, t = ids
    with transaction(migrated) as db:
        evidence = Evidence(
            analysis_session_id=s,
            evidence_type="message",
            storage_reference="fixture",
            integrity_status="unverified",
        )
        db.add(evidence)
        db.flush()
        fields = dict(
            model_name="synthetic",
            model_version="fixture",
            execution_status="skipped",
            evidence_references=[str(evidence.id)],
        )
        ModelRepository(db).save_result(a, s, **fields)
    with pytest.raises(ValueError, match="Evidence unavailable"):
        with transaction(migrated) as db:
            ModelRepository(db).save_result(b, t, **fields)
