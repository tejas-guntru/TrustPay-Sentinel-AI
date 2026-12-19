import pytest
from pydantic import ValidationError

from app.contracts.model_output import ModelOutput
from app.contracts.enums import ReasonCode
from .contract_data import sample


@pytest.mark.parametrize("field,value",[
    ("risk_score",-1),("risk_score",101),("risk_score",True),("risk_score",None),
    ("confidence",1.1),("confidence",float("inf")),("confidence",float("nan")),
    ("execution_time_ms",-1),("execution_status","failed"),("execution_status","skipped"),
    ("execution_status","insufficient_evidence"),("model_version",""),("risk_level","safe"),
    ("reason_codes",["UNREGISTERED"]),("evidence_sufficiency","insufficient"),
    ("warnings",["fixture"]*17),("error_code","FAILED")])
def test_reject_contradictions(field,value):
    with pytest.raises(ValidationError):
        ModelOutput.model_validate({**sample("model"),field:value})


def test_outcomes():
    assert ModelOutput.model_validate(sample("model")).risk_score == 85
    skipped=sample("skipped")
    assert ModelOutput.model_validate(skipped).risk_score is None
    ModelOutput.model_validate(dict(skipped,execution_status="failed",error_code="TIMEOUT"))
    insufficient=dict(skipped,execution_status="insufficient_evidence",evidence_sufficiency="insufficient")
    ModelOutput.model_validate(insufficient)
    for data in (dict(insufficient,risk_level="low"),dict(skipped,risk_score=0)):
        with pytest.raises(ValidationError):
            ModelOutput.model_validate(data)
    assert len({r.localization_key for r in ReasonCode}) == 15
