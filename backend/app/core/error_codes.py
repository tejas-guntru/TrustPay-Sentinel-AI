from enum import StrEnum


class ErrorCode(StrEnum):
    """Stable wire values. Short names retain the Task 1.4 spelling."""
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_AMOUNT = "INVALID_AMOUNT"
    INVALID_UPI_ID = "INVALID_UPI_ID"
    UNSUPPORTED_INPUT = "UNSUPPORTED_INPUT"
    UNSUPPORTED_VERSION = "UNSUPPORTED_VERSION"
    INVALID_REQUEST_ID = "INVALID_REQUEST_ID"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    ACCESS_DENIED = "ACCESS_DENIED"
    INVALID_SESSION_TRANSITION = "INVALID_SESSION_TRANSITION"
    DUPLICATE_REQUEST = "DUPLICATE_REQUEST"
    REQUEST_TOO_LARGE = "REQUEST_TOO_LARGE"
    UNSUPPORTED_MEDIA = "UNSUPPORTED_MEDIA"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    DATABASE_UNAVAILABLE = "DATABASE_UNAVAILABLE"
    DATABASE_TRANSACTION_FAILED = "DATABASE_TRANSACTION_FAILED"
    EXECUTION_TIMEOUT = "EXECUTION_TIMEOUT"
    EXECUTION_CANCELLED = "EXECUTION_CANCELLED"
    ANALYSIS_UNAVAILABLE = "ANALYSIS_UNAVAILABLE"
    EXTERNAL_SERVICE_UNAVAILABLE = "EXTERNAL_SERVICE_UNAVAILABLE"
    INVALID_DEPENDENCY_RESPONSE = "INVALID_DEPENDENCY_RESPONSE"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    INVALID_JSON = "INVALID_JSON"
    INVALID_REQUEST = "INVALID_REQUEST"
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    REQUEST_LIMIT_EXCEEDED = "REQUEST_LIMIT_EXCEEDED"


# HTTP status, fixed public message, manual retry eligibility.
POLICY = {
    ErrorCode.INVALID_INPUT: (422, "Check input fields and remove sensitive information", False),
    ErrorCode.INVALID_AMOUNT: (422, "Enter a valid payment amount.", False),
    ErrorCode.INVALID_UPI_ID: (422, "Enter a valid recipient identifier.", False),
    ErrorCode.UNSUPPORTED_INPUT: (422, "Unsupported input type or payload.", False),
    ErrorCode.UNSUPPORTED_VERSION: (422, "Unsupported schema version", False),
    ErrorCode.INVALID_REQUEST_ID: (422, "Invalid client request identifier.", False),
    ErrorCode.RESOURCE_NOT_FOUND: (404, "Not Found", False),
    ErrorCode.ACCESS_DENIED: (403, "Access denied.", False),
    ErrorCode.INVALID_SESSION_TRANSITION: (409, "Analysis state has changed.", False),
    ErrorCode.DUPLICATE_REQUEST: (409, "Conflicting request identifier.", False),
    ErrorCode.REQUEST_TOO_LARGE: (413, "Request too large", False),
    ErrorCode.UNSUPPORTED_MEDIA: (415, "Expected JSON", False),
    ErrorCode.VALIDATION_FAILED: (422, "Request validation failed.", False),
    ErrorCode.DATABASE_UNAVAILABLE: (503, "Database unavailable.", True),
    ErrorCode.DATABASE_TRANSACTION_FAILED: (500, "Database transaction failed.", False),
    ErrorCode.EXECUTION_TIMEOUT: (504, "The analysis request exceeded its execution deadline.", True),
    ErrorCode.EXECUTION_CANCELLED: (409, "Analysis cancelled.", False),
    ErrorCode.ANALYSIS_UNAVAILABLE: (501, "Backend fraud detection is not yet available.", False),
    ErrorCode.EXTERNAL_SERVICE_UNAVAILABLE: (503, "Service unavailable.", True),
    ErrorCode.INVALID_DEPENDENCY_RESPONSE: (502, "Invalid service response.", True),
    ErrorCode.INTERNAL_ERROR: (500, "Internal server error", False),
    ErrorCode.INVALID_JSON: (400, "Invalid JSON", False),
    ErrorCode.INVALID_REQUEST: (400, "Invalid request.", False),
    ErrorCode.AUTHENTICATION_REQUIRED: (401, "Authentication required.", False),
    ErrorCode.METHOD_NOT_ALLOWED: (405, "Method not allowed.", False),
    ErrorCode.REQUEST_LIMIT_EXCEEDED: (429, "Request limit reached.", True),
}
