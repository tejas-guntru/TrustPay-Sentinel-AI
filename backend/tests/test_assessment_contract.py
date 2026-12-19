import pytest
from pydantic import ValidationError

from app.contracts.assessment import RiskAssessment
from app.contracts.interventions import InterventionRecommendation
from app.contracts.responses import AnalysisResponse
from .contract_data import sample


def test_response():
    for name in ("completed","unavailable"):
        AnalysisResponse.model_validate(sample(name))
    for name in ("invalid_score","invalid_status"):
        with pytest.raises(ValidationError):
            AnalysisResponse.model_validate(sample(name))
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(dict(sample("completed"),model_outputs=[]))


@pytest.mark.parametrize("patch",[dict(status="partial"),dict(status="analysis_unavailable"),
    dict(missing_models=["other"]),dict(final_risk_score=None),dict(confidence=2),
    dict(model_outputs=[]),dict(assessment_version=0),dict(risk_level="unknown"),
    dict(recommended_action="safe")])
def test_invalid_assessment(patch):
    with pytest.raises(ValidationError):
        RiskAssessment.model_validate({**sample("assessment"),**patch})


def test_partial():
    data=sample("assessment")
    RiskAssessment.model_validate(dict(data,status="partial",missing_models=["other"]))
    RiskAssessment.model_validate(dict(data,status="analysis_unavailable",final_risk_score=None,
        confidence=None,risk_level="unknown",model_outputs=[],evidence_sufficiency="unknown",
        recommended_action="insufficient_information"))


def test_intervention():
    data=sample("intervention")
    InterventionRecommendation.model_validate(data)
    for patch in (dict(verification_questions=["sample"]*9),dict(requires_user_confirmation=1),
                  dict(intervention_type="block_payment")):
        with pytest.raises(ValidationError):
            InterventionRecommendation.model_validate({**data,**patch})
