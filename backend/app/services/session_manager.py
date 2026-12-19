"""Internal, transaction-scoped operations. No principal is constructed from HTTP data."""
import hmac
import json
from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.contracts.inputs import InputEnvelope
from app.core.exceptions import (DuplicateRequestException, InvalidStateTransitionException,
                                 OwnershipViolationException, ResourceNotFoundException)
from app.core.request_context import request_id
from app.database.base import utcnow
from app.database.models import AnalysisSession as Row
from app.database.repositories.analysis_repository import AnalysisRepository
from .execution_context import ExecutionContext, failure
from .session_lifecycle import State, NEXT, DB_STATUS, check


@dataclass(frozen=True)
class TrustedOwner:
    """Internal capability supplied by a trusted caller, never a request DTO."""
    user_id: UUID

    def __post_init__(self):
        if not isinstance(self.user_id, UUID):
            raise OwnershipViolationException()


class SessionManager:
    def __init__(self, db, owner: TrustedOwner, settings):
        if not isinstance(owner, TrustedOwner):
            raise OwnershipViolationException()
        self.owner = owner.user_id
        self.db = db
        self.repo = AnalysisRepository(db)
        self.settings = settings

    def get(self, session_id):
        try:
            return self.repo.get(self.owner, session_id)
        except LookupError:
            raise ResourceNotFoundException() from None

    def _lock(self, session_id):
        # Reserve the writer before reading on SQLite. PostgreSQL locks only this row.
        query = select(Row).filter_by(id=session_id, user_id=self.owner)
        if self.db.get_bind().dialect.name == "sqlite":
            self.db.execute(update(Row).filter_by(id=session_id, user_id=self.owner)
                            .values(updated_at=Row.updated_at).execution_options(synchronize_session=False))
        row = self.db.scalar(query.with_for_update().execution_options(populate_existing=True))
        if row is None:
            raise ResourceNotFoundException()
        if row.execution_state is None:
            raise InvalidStateTransitionException()
        return row

    def create(self, envelope: InputEnvelope, *, parent_id=None, version="1.0"):
        key = self.settings.analysis_idempotency_key
        if not key or len(key.get_secret_value().encode()) < 32:
            raise ValueError("Configure a dedicated idempotency key")
        if version not in ("0.1","1.0"):
            raise ValueError("Unsupported execution version")
        canonical = json.dumps([str(self.owner), version, envelope.model_dump(mode="json")],
                               sort_keys=True, separators=(",",":")).encode()
        digest = hmac.digest(key.get_secret_value().encode(), canonical, "sha256").hex()
        attempt = 1
        if parent_id is not None:
            parent = self._lock(parent_id)
            if parent.execution_state not in ("failed","expired","cancelled","analysis_unavailable"):
                raise InvalidStateTransitionException()
            if not hmac.compare_digest(parent.request_digest, digest):
                raise DuplicateRequestException()
            attempt = parent.attempt + 1
        rid = request_id.get()
        ctx = ExecutionContext(UUID(rid) if rid else uuid4(),
                               self.settings.analysis_execution_timeout_seconds, attempt, parent_id)
        insert = sqlite_insert if self.db.get_bind().dialect.name == "sqlite" else pg_insert
        stmt = insert(Row).values(
            id=ctx.session_id, request_id=ctx.request_id, user_id=self.owner,
            execution_state=ctx.state, status=DB_STATUS[ctx.state], session_type=envelope.input_type,
            schema_version=version, client_request_id=envelope.client_request_id,
            attempt=attempt, parent_id=parent_id, request_digest=digest, expires_at=ctx.expires_at,
            started_at=ctx.created_at, created_at=ctx.created_at, updated_at=ctx.created_at,
        ).on_conflict_do_nothing(index_elements=["user_id","client_request_id","attempt"])
        self.db.execute(stmt)
        row = self.db.scalar(select(Row).filter_by(user_id=self.owner,
            client_request_id=envelope.client_request_id, attempt=attempt).execution_options(populate_existing=True))
        if row.parent_id != parent_id or not hmac.compare_digest(row.request_digest, digest):
            raise DuplicateRequestException()
        return row

    def transition(self, session_id, expected, target, code=None):
        row = self._lock(session_id)
        source = State(row.execution_state)
        target = State(target)
        if source == target == State.CANCELLED:
            return row
        if source != State(expected):
            raise InvalidStateTransitionException()
        check(source, target)
        now = max(utcnow(), row.updated_at)
        # Only wall time survives process restarts. A late publication becomes expiry.
        if now >= row.expires_at:
            target = State.EXPIRED
        elif target == State.EXPIRED:
            raise InvalidStateTransitionException()
        values = dict(status=DB_STATUS[target], execution_state=target, updated_at=now,
                      failure_code=failure(target, code))
        if target == State.PROCESSING:
            values["processing_at"] = now
        if target not in NEXT:
            values["completed_at"] = now
        result = self.db.execute(update(Row).filter_by(id=session_id, user_id=self.owner,
            execution_state=source).values(**values).execution_options(synchronize_session=False))
        if result.rowcount != 1:
            raise InvalidStateTransitionException()
        self.db.refresh(row)
        return row

    def cancel(self, session_id):
        row = self._lock(session_id)
        return self.transition(session_id, row.execution_state, State.CANCELLED)

    def overdue(self):
        return self.db.scalars(select(Row).where(Row.user_id==self.owner,
            Row.execution_state.in_(list(NEXT)), Row.expires_at<=utcnow()).limit(100)).all()
