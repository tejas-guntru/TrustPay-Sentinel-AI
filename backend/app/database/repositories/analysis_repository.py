from uuid import uuid4

from sqlalchemy import select, update
from app.database.base import utcnow
from app.core.exceptions import InvalidStateTransitionException
from app.core.request_context import request_id as current_request_id
from uuid import UUID
from sqlalchemy.orm import Session

from app.database.models import AnalysisSession, InputRecord
from app.schemas.database import NormalizedData


class AnalysisRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, owner, session_type, request_id=None):
        row = AnalysisSession(
            user_id=owner, session_type=session_type, request_id=request_id or (UUID(current_request_id.get()) if current_request_id.get() else uuid4())
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get(self, owner, session_id):
        row = self.db.scalar(
            select(AnalysisSession).filter_by(id=session_id, user_id=owner)
        )
        if row is None:
            raise LookupError("Analysis unavailable")
        return row

    def update_status(self, owner, session_id, status):
        """Compatibility for legacy coarse sessions only. Managed rows require SessionManager."""
        self.get(owner, session_id)
        sources = {"processing": ["pending"], "completed": ["pending","processing"],
                   "failed": ["pending","processing"], "cancelled": ["pending","processing"]}
        stmt = update(AnalysisSession).where(
            AnalysisSession.id == session_id, AnalysisSession.user_id == owner,
            AnalysisSession.execution_state.is_(None),
            AnalysisSession.status.in_(sources.get(status, [])),
        ).values(status=status, completed_at=None if status == "processing" else utcnow())
        if self.db.execute(stmt.execution_options(synchronize_session=False)).rowcount != 1:
            raise InvalidStateTransitionException()
        row = self.get(owner, session_id)
        self.db.refresh(row)
        return row

    def add_input(self, owner, session_id, input_type, input_source, data):
        self.get(owner, session_id)
        normalized = NormalizedData.model_validate(data)
        row = InputRecord(
            analysis_session_id=session_id,
            input_type=input_type,
            input_source=input_source,
            normalized_data=normalized.model_dump(exclude_none=True),
            validation_status="validated",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def history(self, owner):
        return self.db.scalars(
            select(AnalysisSession)
            .filter_by(user_id=owner)
            .order_by(AnalysisSession.started_at.desc())
        ).all()
