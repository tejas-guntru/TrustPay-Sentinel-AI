"""Run from backend with python -m app.contracts.generate."""
import json
from pathlib import Path

from pydantic.json_schema import models_json_schema
from app.schemas.analysis import AnalysisRequest, Unavailable
from .inputs import InputEnvelope, NormalizedInput, PAYLOADS
from .features import ExtractedFeature, ExtractedFeatureSet
from .model_input import ModelInput
from .evidence import EvidenceReference
from .model_output import ModelOutput
from .assessment import RiskAssessment
from .interventions import InterventionRecommendation
from .responses import AnalysisResponse
from .errors import ApiError
from .enums import ReasonCode

ROOT = Path(__file__).resolve().parents[2]
MODELS = [InputEnvelope, *PAYLOADS.values(), NormalizedInput, ExtractedFeature,
          ExtractedFeatureSet, EvidenceReference, ModelInput, ModelOutput, RiskAssessment,
          InterventionRecommendation, AnalysisResponse, ApiError, AnalysisRequest, Unavailable]


def artifacts():
    example = ROOT / "contracts/examples/request.json"
    from app.services.contract_adapter import adapt
    legacy = AnalysisRequest.model_validate_json(example.with_name("legacy.json").read_text(encoding="utf-8"))
    current = adapt(legacy.model_dump()).model_dump(mode="json")
    # A fixed synthetic capture time keeps the Python-to-Java fixture reproducible.
    request = InputEnvelope.model_validate({**current, "captured_at":"2026-01-01T00:00:00Z"})
    yield example, request.model_dump(mode="json", exclude_none=True)
    qr = dict(request.model_dump(mode="json",exclude_none=True),input_type="qr_code",
              input_source="qr",context={"source":"qr","origin":"qr"},
              payload={"decoded_content":"upi://pay?pa=demo%40example&am=1500&am=2500&cu=INR"})
    yield example.with_name("qr_conflict.json"), InputEnvelope.model_validate(qr).model_dump(mode="json",exclude_none=True)
    for model in MODELS:
        yield ROOT / "contracts/schemas" / (model.__name__+".json"), model.model_json_schema()
    yield ROOT / "contracts/reasons.json", {r.value:r.localization_key for r in ReasonCode}
    # The Android client consumes only the structural rules of these wire models.
    models = [InputEnvelope, AnalysisResponse, AnalysisRequest, ApiError, EvidenceReference]
    _, bundle = models_json_schema([(model,"validation") for model in models])
    yield ROOT.parent/"android/app/src/main/resources/trustpay-contracts.json", bundle["$defs"]


def encode(data):
    return json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+"\n"


if __name__ == "__main__":
    for path, data in artifacts():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(encode(data),encoding="utf-8",newline="\n")
        print(path.name)
