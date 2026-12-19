import re
from typing import Annotated, Literal
from pydantic import AfterValidator, BeforeValidator, Field, StrictBool, StrictFloat, StrictInt, StrictStr, model_validator

from .common import Contract, Confidence, Instant, Ref, Text, Version, reviewed, Duration

Integer = Annotated[StrictInt, Field(ge=-(2**63), lt=2**63)]


def decimal_value(value):
    # Never reinterpret overflowing integers as rounded floating point features.
    if isinstance(value, int):
        raise ValueError("Expected a decimal")
    return value


def feature_text(value):
    # Tokens split out of already reviewed amounts, dates, times and offsets
    # lose their currency prefix. Still reject credential and card patterns.
    if re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?[.,]?",value):
        return value
    if re.fullmatch(r"\d{4}-\d\d-\d\dT[0-9:.+-]{8,24}",value):
        return value
    return reviewed(value)


Scalar = StrictBool | Integer | Annotated[StrictFloat, BeforeValidator(decimal_value)] | Annotated[StrictStr, Field(min_length=1, max_length=500), AfterValidator(feature_text)]


class StructuredValue(Contract):
    label: Ref
    values: list[Scalar] = Field(min_length=1, max_length=16)


class ExtractedFeature(Contract):
    feature_name: Ref
    feature_type: Literal["boolean", "integer", "decimal", "string", "structured"]
    feature_value: Scalar | StructuredValue
    extraction_method: Ref
    extractor_version: Version
    confidence: Confidence | None
    source_reference: Ref
    extracted_at: Instant

    @model_validator(mode="after")
    def typed(self):
        types = {bool:"boolean", int:"integer", float:"decimal", str:"string", StructuredValue:"structured"}
        if types[type(self.feature_value)] != self.feature_type:
            raise ValueError("Incorrect feature type")
        return self


class ExtractedFeatureSet(Contract):
    input_reference: Ref
    feature_schema_version: Version
    extraction_ms: Duration | None = None
    features: list[ExtractedFeature] = Field(max_length=128)
    extraction_status: Literal["completed", "partial", "failed", "skipped"]
    missing_features: list[Ref] = Field(max_length=128)
    warnings: list[Text] = Field(max_length=32)

    @model_validator(mode="after")
    def consistent(self):
        names = {f.feature_name for f in self.features}
        if len(names) != len(self.features) or names.intersection(self.missing_features):
            raise ValueError("Ambiguous features")
        if self.extraction_status in ("failed", "skipped") and names:
            raise ValueError("No results expected")
        if (self.extraction_status == "partial" and not self.missing_features) or (
            self.extraction_status == "completed" and self.missing_features
        ):
            raise ValueError("Missing feature list conflicts with status")
        return self
