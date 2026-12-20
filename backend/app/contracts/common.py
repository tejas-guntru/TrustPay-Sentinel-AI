import re
from typing import Annotated, Literal

from pydantic import (AfterValidator, AwareDatetime, BaseModel, BeforeValidator,
                      ConfigDict, Field, StrictFloat, StrictInt, StrictStr)

from app.schemas.analysis import sanitized_text


def clean(value: str) -> str:
    if re.search(r"(?i)(?:https?://[^/ ]+@|[?&](?:key|sig|access_token)=|file://|[a-z]:\\|(?:^|\s)/(?:home|var|tmp|data)/|(?:otp|password|token|secret|pin|cvv)[_:-])", value):
        raise ValueError("Private data")
    # Reuse the existing payment text checks, including the UUID exception.
    return sanitized_text(value, "client_request_id")


def reviewed(value: str) -> str:
    """Keep request language and contextual amounts, never credential values."""
    from urllib.parse import unquote
    for text in (value, unquote(value)):
        if re.search(r"(?i)[\ud800-\udfff\x7f-\x9f\u202a-\u202e\u2066-\u2069]|(?<![a-z])(?:otp|pin|cvv|ओटीपी|ఓటీపీ).{0,20}\d|\d.{0,10}(?:otp|pin|cvv)(?![a-z])|(?:\d[ -]?){12,}|[?&](?:auth|code|password|token|secret)=", text):
            raise ValueError("Remove private data")
        probe = re.sub(r"(?i)\b(?:upi[ -]?)?(?:otp|pin|cvv)\b(?!\s*[:=-])", "credential", text)
        probe = re.sub(r"(?i)(?:\bINR|₹|\bRs\.?|[?&]am=|amount[: ]+)\s*\d{1,7}(?:\.\d{1,2})?(?!\d)|\b\d{1,7}\s*(?:रुपये|రూపాయలు)|\b(?:\d{4}[-/]\d\d[-/]\d\d|\d\d[-/]\d\d[-/]\d{4})\b", "number", probe)
        clean(probe)
    return value


Reviewed = Annotated[StrictStr, Field(min_length=1, max_length=500), AfterValidator(reviewed)]


def timestamp(value):
    from datetime import datetime
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", value
    ):
        raise ValueError("Expected an RFC 3339 timestamp")
    return value


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, hide_input_in_errors=True)


Text = Annotated[StrictStr, Field(min_length=1, max_length=500), AfterValidator(clean)]
Ref = Annotated[StrictStr, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$"), AfterValidator(clean)]
Version = Annotated[StrictStr, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,31}$"), AfterValidator(clean)]
Instant = Annotated[AwareDatetime, BeforeValidator(timestamp)]
Money = Annotated[StrictInt, Field(ge=1, le=100_000_000)]
Score = Annotated[StrictInt, Field(ge=0, le=100)]
Confidence = Annotated[StrictFloat, Field(ge=0, le=1)]
Duration = Annotated[StrictInt, Field(ge=0, le=2147483647)]
ValidationState = Literal["valid", "invalid", "missing", "partial"]
Refs = Annotated[list[Ref], Field(max_length=32)]
