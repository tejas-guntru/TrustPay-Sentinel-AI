from typing import Literal
from app.core.error_codes import ErrorCode
from pydantic import Field, StrictBool

from .common import Contract, Ref, Text


class FieldError(Contract):
    field: Literal["payload.amount_minor_units","payload","payload.upi_id","payload.identifier","client_request_id","input_type","schema_version","request"]
    code: Literal["INVALID","OUT_OF_RANGE","UNSUPPORTED"]


class ApiError(Contract):
    schema_version: Literal["1.0"] = "1.0"
    request_id: Ref
    error_code: ErrorCode
    message: Text
    field_errors: list[FieldError] = Field(max_length=16)
    retryable: StrictBool
