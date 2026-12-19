from .error_codes import ErrorCode, POLICY
from app.contracts.errors import FieldError


class TrustPayException(Exception):
    default = ErrorCode.INTERNAL_ERROR
    component = "application"

    def __init__(self, code=None, *, field=None, issue="INVALID"):
        self.code = ErrorCode(code or self.default)
        self.status, self.message, self.retryable = POLICY[self.code]
        self.fields = [FieldError(field=field, code=issue)] if field else []
        super().__init__(self.code.value)


class ValidationException(TrustPayException):
    default = ErrorCode.INVALID_INPUT
    component = "validation"


class InvalidInputException(ValidationException):
    default = ErrorCode.INVALID_INPUT


class UnsupportedInputException(ValidationException):
    default = ErrorCode.UNSUPPORTED_INPUT


class UnsupportedSchemaVersionException(ValidationException):
    default = ErrorCode.UNSUPPORTED_VERSION


class ResourceException(TrustPayException):
    default = ErrorCode.RESOURCE_NOT_FOUND
    component = "resource"


class ResourceNotFoundException(ResourceException):
    default = ErrorCode.RESOURCE_NOT_FOUND


class OwnershipViolationException(ResourceException):
    default = ErrorCode.ACCESS_DENIED


class SessionException(TrustPayException):
    default = ErrorCode.INVALID_SESSION_TRANSITION
    component = "session"


class InvalidStateTransitionException(SessionException):
    default = ErrorCode.INVALID_SESSION_TRANSITION


class DuplicateRequestException(SessionException):
    default = ErrorCode.DUPLICATE_REQUEST


class ExecutionCancelledException(SessionException):
    default = ErrorCode.EXECUTION_CANCELLED


class ExecutionTimeoutException(SessionException):
    default = ErrorCode.EXECUTION_TIMEOUT


class DependencyException(TrustPayException):
    default = ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE
    component = "dependency"


class DatabaseUnavailableException(DependencyException):
    default = ErrorCode.DATABASE_UNAVAILABLE


class DatabaseTransactionException(DependencyException):
    default = ErrorCode.DATABASE_TRANSACTION_FAILED


class ExternalServiceUnavailableException(DependencyException):
    default = ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE


class InvalidDependencyResponseException(DependencyException):
    default = ErrorCode.INVALID_DEPENDENCY_RESPONSE


class AnalysisUnavailableException(TrustPayException):
    default = ErrorCode.ANALYSIS_UNAVAILABLE
    component = "analysisunavailable"


class InternalApplicationException(TrustPayException):
    default = ErrorCode.INTERNAL_ERROR
    component = "internalapplication"
