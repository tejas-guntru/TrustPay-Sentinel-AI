from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import ModelResult, RiskAssessment
from .analysis_repository import AnalysisRepository


class ModelRepository:
    def __init__(self, db: Session):
        self.db = db
        self.analysis = AnalysisRepository(db)

    def save_result(self, owner, session_id, **fields):
        self.analysis.get(owner, session_id)
        if not fields.keys() <= set(ModelResult.__table__.columns.keys()) - {
            "id",
            "analysis_session_id",
            "created_at",
        }:
            raise ValueError("Invalid result fields")
        row = ModelResult(analysis_session_id=session_id, **fields)
        self.db.add(row)
        self.db.flush()
        return row

    def results(self, owner, session_id):
        self.analysis.get(owner, session_id)
        return self.db.scalars(
            select(ModelResult)
            .filter_by(analysis_session_id=session_id)
            .order_by(ModelResult.created_at)
        ).all()

    def save_assessment(self, owner, session_id, **fields):
        self.analysis.get(owner, session_id)
        if not fields.keys() <= set(RiskAssessment.__table__.columns.keys()) - {
            "id",
            "analysis_session_id",
            "created_at",
        }:
            raise ValueError("Invalid assessment fields")
        row = RiskAssessment(analysis_session_id=session_id, **fields)
        self.db.add(row)
        self.db.flush()
        return row

    def assessments(self, owner, session_id):
        self.analysis.get(owner, session_id)
        return self.db.scalars(
            select(RiskAssessment)
            .filter_by(analysis_session_id=session_id)
            .order_by(RiskAssessment.assessment_version)
        ).all()
