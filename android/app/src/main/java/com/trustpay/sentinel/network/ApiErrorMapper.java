package com.trustpay.sentinel.network;

import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.ApiError;
import com.trustpay.sentinel.models.Wire;
import java.util.UUID;

/** Only local messages and canonical server UUIDs can reach the UI. */
public final class ApiErrorMapper {
    private ApiErrorMapper() {}

    private enum Kind {
        INVALID_INPUT(422, "Check the payment fields and remove sensitive information.", false, false),
        INVALID_AMOUNT(422, "Enter a valid payment amount.", false, false),
        INVALID_UPI_ID(422, "Enter a valid recipient identifier.", false, false),
        UNSUPPORTED_INPUT(422, "Unsupported input type or payload.", false, false),
        UNSUPPORTED_VERSION(422, "Unsupported schema version", false, false),
        INVALID_REQUEST_ID(422, "Invalid client request identifier.", false, false),
        RESOURCE_NOT_FOUND(404, "Not Found", false, false),
        ACCESS_DENIED(403, "Access denied.", false, false),
        INVALID_SESSION_TRANSITION(409, "Analysis state changed. Start a new request.", false, false),
        DUPLICATE_REQUEST(409, "Conflicting request identifier.", false, false),
        REQUEST_TOO_LARGE(413, "Shorten the request and try again.", false, false),
        UNSUPPORTED_MEDIA(415, "Expected JSON", false, false),
        VALIDATION_FAILED(422, "Validation failed. Correct your input.", false, false),
        DATABASE_UNAVAILABLE(503, "Database unavailable. Retry later.", true, true),
        DATABASE_TRANSACTION_FAILED(500, "Database transaction failed.", false, true),
        EXECUTION_TIMEOUT(504, "Analysis timed out. Retry when ready.", true, true),
        EXECUTION_CANCELLED(409, "Analysis cancelled.", false, false),
        ANALYSIS_UNAVAILABLE(501, "Backend fraud detection is not yet available.", false, true),
        EXTERNAL_SERVICE_UNAVAILABLE(503, "Service unavailable.", true, true),
        INVALID_DEPENDENCY_RESPONSE(502, "Invalid service response.", true, true),
        INTERNAL_ERROR(500, "Backend error. Retry later.", false, true),
        INVALID_JSON(400, "Invalid JSON", false, false),
        INVALID_REQUEST(400, "Invalid request.", false, false),
        AUTHENTICATION_REQUIRED(401, "Authentication required.", false, false),
        METHOD_NOT_ALLOWED(405, "Method not allowed.", false, false),
        REQUEST_LIMIT_EXCEEDED(429, "Request limit reached.", true, true);

        final int status;
        final String message;
        final boolean retry, local;
        Kind(int status,String message,boolean retry,boolean local) {
            this.status=status;
            this.message=message;
            this.retry=retry;
            this.local=local;
        }

        ApiException error(String id) {
            return new ApiException(name(),message,retry,local,id);
        }
    }

    public static String correlation(String id,String header) {
        if(id==null || !UUID.fromString(id).toString().equals(id) || (header!=null && !header.equals(id)))
            throw new IllegalArgumentException("Invalid request reference");
        return id;
    }

    public static ApiException parse(int status,String body,String header) {
        try {
            JsonObject obj=Wire.read(body);
            if(!obj.has("schema_version")) throw new IllegalArgumentException();
            ApiError data=Wire.parse(obj,ApiError.class);
            Kind kind=Kind.valueOf(data.error_code);
            String id=correlation(data.request_id,header);
            if(status!=kind.status || data.retryable!=kind.retry) throw new IllegalArgumentException();
            return kind.error(id);
        } catch(RuntimeException invalid) {
            return malformed(status);
        }
    }

    static ApiException malformed(int status) {
        return status>=400 && status<500 && status!=429
            ? new ApiException("INVALID_RESPONSE","Check your request. Invalid error response.",false,false,null)
            : ApiException.invalid();
    }

    static ApiException unavailable(String id) {
        return Kind.ANALYSIS_UNAVAILABLE.error(correlation(id,null));
    }

    static ApiException http(int status) {
        switch(status) {
            case 400: return Kind.INVALID_REQUEST.error(null);
            case 401: return Kind.AUTHENTICATION_REQUIRED.error(null);
            case 403: return Kind.ACCESS_DENIED.error(null);
            case 404: return Kind.RESOURCE_NOT_FOUND.error(null);
            case 405: return Kind.METHOD_NOT_ALLOWED.error(null);
            case 409: return Kind.DUPLICATE_REQUEST.error(null);
            case 413: return Kind.REQUEST_TOO_LARGE.error(null);
            case 415: return Kind.UNSUPPORTED_MEDIA.error(null);
            case 422: return Kind.VALIDATION_FAILED.error(null);
            case 429: return Kind.REQUEST_LIMIT_EXCEEDED.error(null);
            case 500: return Kind.INTERNAL_ERROR.error(null);
            case 501: return Kind.ANALYSIS_UNAVAILABLE.error(null);
            case 502: return Kind.INVALID_DEPENDENCY_RESPONSE.error(null);
            case 503: return Kind.EXTERNAL_SERVICE_UNAVAILABLE.error(null);
            case 504: return Kind.EXECUTION_TIMEOUT.error(null);
            default: return ApiException.invalid();
        }
    }
}
