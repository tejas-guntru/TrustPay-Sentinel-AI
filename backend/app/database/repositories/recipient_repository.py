import hmac

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import Recipient, RecipientInteraction
from .analysis_repository import AnalysisRepository


class RecipientRepository:
    def __init__(self, db: Session, settings):
        self.db = db
        self.key = settings.recipient_hmac_key

    def get_or_create(self, identifier, identifier_type):
        """Return only the global directory ID. Never expose other users' histories."""
        if not self.key or len(self.key.get_secret_value().encode()) < 32:
            raise ValueError("Configure a strong recipient key")
        identifier = identifier.strip()
        if not identifier:
            raise ValueError("Empty identifier")
        if identifier_type == "upi_id":
            identifier = identifier.casefold()
        digest = hmac.digest(
            self.key.get_secret_value().encode(),
            f"{identifier_type}:{identifier}".encode(),
            "sha256",
        ).hex()
        query = select(Recipient.id).filter_by(recipient_identifier_hash=digest)
        found = self.db.scalar(query)
        if found:
            return found
        try:
            with self.db.begin_nested():
                row = Recipient(
                    recipient_identifier_hash=digest,
                    identifier_type=identifier_type,
                    masked_identifier=(
                        "***" + identifier[-2:] if len(identifier) > 4 else "***"
                    ),
                )
                self.db.add(row)
                self.db.flush()
                return row.id
        except IntegrityError:
            found = self.db.scalar(query)
            if found is None:
                raise
            return found

    def record(
        self,
        owner,
        session_id,
        recipient_id,
        interaction_type,
        amount_minor_units,
        interaction_status,
        interaction_source,
        currency="INR",
    ):
        AnalysisRepository(self.db).get(owner, session_id)
        row = RecipientInteraction(
            user_id=owner,
            analysis_session_id=session_id,
            recipient_id=recipient_id,
            interaction_type=interaction_type,
            amount_minor_units=amount_minor_units,
            interaction_status=interaction_status,
            interaction_source=interaction_source,
            currency=currency,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def history(self, owner, recipient_id):
        return self.db.scalars(
            select(RecipientInteraction)
            .filter_by(user_id=owner, recipient_id=recipient_id)
            .order_by(RecipientInteraction.occurred_at.desc())
        ).all()

    def familiarity(self, owner, recipient_id):
        rows = self.history(owner, recipient_id)
        return {
            "interaction_count": len(rows),
            "last_seen": rows[0].occurred_at if rows else None,
            "provider_confirmed_payments": sum(
                r.interaction_source == "authorized_provider"
                and r.interaction_type == "confirmed_payment"
                for r in rows
            ),
        }
