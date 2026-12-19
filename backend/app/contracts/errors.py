from typing import Literal
from pydantic import Field, StrictBool

from .common import Contract, Ref, Text


class FieldError(Contract):
    field: Literal["payload.amount_minor_units","payload","input_type","schema_version","request"]
    code: Literal["INVALID","OUT_OF_RANGE","UNSUPPORTED"]


class ApiError(Contract):
    schema_version: Literal["1.0"] = "1.0"
    request_id: Ref
    error_code: Literal["INVALID_AMOUNT","INVALID_INPUT","UNSUPPORTED_VERSION","UNSUPPORTED_INPUT",
                        "INVALID_JSON","REQUEST_TOO_LARGE","UNSUPPORTED_MEDIA"]
    message: Text
    field_errors: list[FieldError] = Field(max_length=16)
    retryable: StrictBool
