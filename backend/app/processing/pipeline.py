from time import monotonic
from uuid import uuid4

from app.contracts.inputs import InputEnvelope, NormalizedInput
from app.contracts.features import ExtractedFeatureSet, ExtractedFeature
from app.contracts.model_input import ModelInput
from app.database.base import utcnow
from .extract import identifier, qr, url, text_features, document
from .registry import DOC, QR, REGISTRY, MODELS
from .history import AuthorizedHistory


def route(env, warnings):
    kind, p, ctx = env.input_type, env.payload, env.context
    payload = p.model_dump(exclude_none=True)
    raw = next((payload[k] for k in ("sanitized_text","sanitized_extracted_text",
                "sanitized_transcript","note") if k in payload), "")
    if kind == "invoice":
        raw = p.extracted_fields.description
    if kind in QR:
        raw_uri = payload.get("link_text") or payload["decoded_content"]
        data = qr(raw_uri,warnings)
        if data["payload_type"] == "plain_text":
            raw = raw_uri
        elif data.get("note"):
            raw = data["note"]
    elif kind == "url":
        data = url(p.url_text)
    else:
        data = {}
    if raw or ctx.details:
        combined = "\n".join(filter(None,(raw,ctx.details if kind=="manual_payment" else None)))
        if combined:
            extracted = text_features(combined if len(combined)<=500 else raw,warnings)
            if len(combined)>500:
                warnings.append("CONTEXT_SEPARATE")
                # Keep note offsets scoped to the note. Context has its own evidence.
                extra = text_features(ctx.details, warnings)
                for key, value in extra.items():
                    if key.endswith("_count") and isinstance(value, int):
                        extracted[key] = extracted.get(key, 0) + value
                for key in ("amounts", "identifiers"):
                    extracted[key] = list(dict.fromkeys(extracted.get(key, []) + extra.get(key, [])))[:64]
                for key in ("amount_minor_units", "recipient_identifier"):
                    if key in extra:
                        extracted.setdefault(key, extra[key])
            if kind in QR:
                for name in ("amount_minor_units","currency","recipient_identifier","local_part","handle","syntax_valid"):
                    extracted.pop(name,None)
            data = {**extracted, **data}
    if kind == "manual_payment":
        if data.get("amount_minor_units"):
            data["instruction_amount"] = data["amount_minor_units"]
        if data.get("recipient_identifier"):
            data["instruction_recipient"] = data["recipient_identifier"]
        data.update(identifier(p.upi_id))
    elif kind == "upi_id":
        data.update(identifier(p.identifier),claimed_recipient_name=p.declared_recipient_name)
    elif kind == "voice_transcript":
        data.update(recognition_available=ctx.origin=="speech" or ctx.corrected_from=="speech" or p.transcription_confidence is not None)
    elif kind in DOC:
        if kind=="payment_receipt" and p.claimed_amount_minor_units:
            data["amount_minor_units"] = p.claimed_amount_minor_units
        if kind=="invoice" and p.extracted_fields.invoice_reference:
            data["invoice_number"] = p.extracted_fields.invoice_reference
    for name in ("amount_minor_units","currency","transaction_reference","claimed_recipient_name",
                 "intent","note","masked_transaction_reference","claimed_payment_status","transcription_confidence"):
        if name in payload:
            data[name] = payload[name]
    if kind in DOC:
        provided = payload.get("amount_minor_units",payload.get("claimed_amount_minor_units"))
        if provided and provided not in data.get("amounts",[]):
            data.setdefault("amounts",[]).append(provided)
        document(data,raw,ctx)
    data.update(ctx.model_dump(mode="json",exclude_none=True))
    data["language"] = env.language.value
    if env.captured_at:
        data["captured_at"] = env.captured_at.isoformat()
    return data


def process(env: InputEnvelope, analysis_reference=None, *, history: AuthorizedHistory | None = None):
    """One validated input per call. No persistence, external I/O or model inference."""
    start = monotonic()
    ref, now = str(uuid4()), utcnow()
    warnings = []
    data = route(env,warnings)
    kind = env.input_type.value
    origin = env.context.origin or ("uri" if kind=="upi_link" else "user_declared")
    features, evidence = [], {}
    observations = {}
    if history is not None:
        observations = history.observations(data,env.captured_at)
        data.update(observations)
        evidence["history"] = dict(evidence_id=str(uuid4()), evidence_type="indicator",
            source_type=history.source, source_reference=history.evidence_reference,
            sanitized_description="Supplied event sequence", verification_status="unverified")
    for name, value in data.items():
        if value is None or value == "" or value == []:
            continue
        spec = REGISTRY[name]
        source = "context" if name in env.context.model_fields_set else "payload"
        if kind=="manual_payment" and env.context.details and name not in (
            "currency","amount_minor_units","recipient_identifier","local_part","handle","syntax_valid",
            "intent","note","claimed_recipient_name","transaction_reference") and source=="payload":
            source = "combined" if env.payload.note else "context"
        if name in ("captured_at","language"):
            source = "envelope"
        if name in observations:
            source = "history"
        if source not in evidence:
            evidence[source] = dict(evidence_id=str(uuid4()),evidence_type={
                "qr_code":"qr_image","voice_transcript":"transcript","sms":"message","scam_message":"message",
                **{k:k for k in DOC}}.get(kind,"indicator") if source=="payload" else "indicator",
                source_type="locally_extracted" if source=="payload" and origin in ("ocr","speech","qr","document") else "user_provided",
                source_reference="note_and_details" if source=="combined" else source, sanitized_description="Unverified "+(origin if source=="payload" else "declaration"),
                verification_status="unverified")
        if isinstance(value,list):
            if len(value)>16:
                warnings.append("LIST_LIMIT_"+name)
            value = dict(label=name,values=value[:16])
        features.append(ExtractedFeature(feature_name=name,feature_type=spec["type"],feature_value=value,
            extraction_method=spec["method"],extractor_version=spec["version"],confidence=None,
            source_reference=evidence[source]["evidence_id"],extracted_at=now))
    present = {f.feature_name for f in features}
    needed = {field for m in MODELS.values() if kind in m["inputs"] for field in m["required"]+m["optional"]}
    missing = sorted(name for name in needed-present if kind in REGISTRY[name]["inputs"]
                     and not (name.endswith("_spans") and data.get(name[:-6]+"_count")==0))
    warnings = list(dict.fromkeys(warnings))
    fields = env.payload.model_dump(exclude_none=True)
    for key in ("sanitized_text","sanitized_transcript","sanitized_extracted_text"):
        if key in fields:
            fields[key] = data["normalized_text"]
    normalized = NormalizedInput(input_type=kind, input_reference=ref,normalization_version="1.0",
        normalized_fields=fields, validation_status="partial" if warnings else "valid",
        validation_errors=warnings, source_metadata=env.context,normalized_at=now)
    feature_set = ExtractedFeatureSet(input_reference=ref,feature_schema_version="1.0",
        features=features, extraction_status="partial" if missing else "completed",
        missing_features=missing,warnings=warnings+["CLAIMS_UNVERIFIED"],
        extraction_ms=int((monotonic()-start)*1000))
    return ModelInput(analysis_reference=analysis_reference or str(uuid4()),input_reference=ref,
        normalized_input=normalized, extracted_features=feature_set,available_evidence=list(evidence.values()),
        requested_language=env.language,model_context=dict(policy_version="1.0",captured_at=env.captured_at,
        client_version=env.client_version,consent_reference=getattr(env.payload,"consent_reference",None)))


def for_model(prepared: ModelInput, model_id: str):
    """Return referenced observations and gaps without drawing any conclusion."""
    model = MODELS[model_id]
    kind = prepared.normalized_input.input_type.value
    names = set(model["required"] + model["optional"])
    selected = {f.feature_name:f for f in prepared.extracted_features.features if f.feature_name in names}
    prepared.check_evidence([f.source_reference for f in selected.values()])
    return {
        "applicable":kind in model["inputs"],
        "features":selected,
        "missing_required":sorted(set(model["required"])-selected.keys()),
        "missing_optional":sorted(set(model["optional"]).intersection(prepared.extracted_features.missing_features)),
        "dependency":model["dependency"],
    }
