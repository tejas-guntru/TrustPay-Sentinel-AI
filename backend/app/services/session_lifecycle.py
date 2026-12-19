from enum import StrEnum

from app.core.exceptions import InvalidStateTransitionException


class State(StrEnum):
    CREATED = "created"
    VALIDATING = "validating"
    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    ANALYSIS_UNAVAILABLE = "analysis_unavailable"


NEXT = {
    State.CREATED: {State.VALIDATING, State.CANCELLED, State.EXPIRED},
    State.VALIDATING: {State.PROCESSING, State.FAILED, State.CANCELLED, State.EXPIRED},
    State.PROCESSING: {State.COMPLETED, State.PARTIAL, State.FAILED, State.CANCELLED,
                       State.EXPIRED, State.ANALYSIS_UNAVAILABLE},
}

# The coarse status is for existing readers. execution_state is authoritative.
DB_STATUS = {
    State.CREATED: "pending", State.VALIDATING: "pending", State.PROCESSING: "processing",
    State.COMPLETED: "completed", State.PARTIAL: "completed", State.FAILED: "failed",
    State.CANCELLED: "cancelled", State.EXPIRED: "failed", State.ANALYSIS_UNAVAILABLE: "failed",
}
PUBLIC_STATUS = {**DB_STATUS, State.PARTIAL: "partial", State.ANALYSIS_UNAVAILABLE: "analysis_unavailable"}


def check(current, target):
    if target not in NEXT.get(current, ()):
        raise InvalidStateTransitionException()
