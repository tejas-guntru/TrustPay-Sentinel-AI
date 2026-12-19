from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import RLock
from time import monotonic
from typing import Callable
from uuid import UUID, uuid4

from app.core.error_codes import ErrorCode
from app.core.exceptions import ExecutionTimeoutException, ExecutionCancelledException
from app.database.base import utcnow
from .session_lifecycle import State, NEXT, check


@dataclass(slots=True)
class ExecutionContext:
    request_id: UUID
    timeout: float
    attempt: int = 1
    parent_id: UUID | None = None
    clock: Callable = field(default=monotonic, repr=False)
    session_id: UUID = field(default_factory=uuid4, init=False)
    state: State = field(default=State.CREATED, init=False)
    client_request_id: str | None = field(default=None, init=False)
    input_type: str | None = field(default=None, init=False)
    schema_version: str | None = field(default=None, init=False)
    created_at: datetime = field(default_factory=utcnow, init=False)
    updated_at: datetime = field(init=False)
    started_at: datetime | None = field(default=None, init=False)
    completed_at: datetime | None = field(default=None, init=False)
    failure_code: ErrorCode | None = field(default=None, init=False)
    _start: float = field(init=False)
    _end: float | None = field(default=None, init=False)
    _lock: RLock = field(default_factory=RLock, init=False, repr=False)

    def __post_init__(self):
        if not 0 < self.timeout <= 16 or not 1 <= self.attempt <= 2147483647:
            raise ValueError("Invalid execution limits")
        self._start = self.clock()
        self.updated_at = self.created_at

    def bind(self, envelope, version):
        with self._lock:
            check(self.state, State.PROCESSING)
            self.client_request_id = envelope.client_request_id
            self.input_type = envelope.input_type
            self.schema_version = version

    @property
    def deadline(self):
        return self._start + self.timeout

    @property
    def expires_at(self):
        return self.created_at + timedelta(seconds=self.timeout)

    @property
    def duration_ms(self):
        now = self.clock() if self._end is None else self._end
        return max(0, int((now - self._start) * 1000))

    @property
    def cancelled(self):
        return self.state == State.CANCELLED

    def checkpoint(self):
        with self._lock:
            if self.state in NEXT and self.clock() >= self.deadline:
                self._set(State.EXPIRED, ErrorCode.EXECUTION_TIMEOUT)
            if self.state == State.EXPIRED:
                raise ExecutionTimeoutException()
            if self.cancelled:
                raise ExecutionCancelledException()

    def _set(self, target, code):
        check(self.state, target)
        self.updated_at = max(self.updated_at, utcnow())
        self.state = target
        if target == State.PROCESSING:
            self.started_at = self.updated_at
        if target not in NEXT:
            self.completed_at = self.updated_at
            self._end = self.clock()
            self.failure_code = code

    def transition(self, target, code=None):
        with self._lock:
            target = State(target)
            if self.cancelled and target == State.CANCELLED:
                return False
            self.checkpoint()
            self._set(target, failure(target, code))
            return True

    def cancel(self):
        return self.transition(State.CANCELLED)

    def retry(self):
        with self._lock:
            if self.state not in {State.FAILED, State.CANCELLED, State.EXPIRED, State.ANALYSIS_UNAVAILABLE}:
                from app.core.exceptions import InvalidStateTransitionException
                raise InvalidStateTransitionException()
            child = ExecutionContext(uuid4(), self.timeout, self.attempt+1, self.session_id, self.clock)
            child.client_request_id = self.client_request_id
            child.input_type = self.input_type
            child.schema_version = self.schema_version
            return child


def failure(target, code=None):
    if target == State.FAILED:
        return ErrorCode(code or ErrorCode.INTERNAL_ERROR)
    return {State.EXPIRED: ErrorCode.EXECUTION_TIMEOUT,
            State.CANCELLED: ErrorCode.EXECUTION_CANCELLED,
            State.ANALYSIS_UNAVAILABLE: ErrorCode.ANALYSIS_UNAVAILABLE}.get(target)
