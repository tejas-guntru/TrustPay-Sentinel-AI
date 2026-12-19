from app.contracts.inputs import InputEnvelope
from app.schemas.analysis import AnalysisRequest


def adapt(data: dict) -> InputEnvelope:
    if data.get("schema_version") == "0.1":
        flat = AnalysisRequest.model_validate(data).model_dump()
        payload = {key:flat.pop(key) for key in ("upi_id","amount_minor_units","currency","note","intent")}
        data = {**flat, "schema_version":"1.0", "input_source":flat["context"]["source"], "payload":payload}
    return InputEnvelope.model_validate(data)
