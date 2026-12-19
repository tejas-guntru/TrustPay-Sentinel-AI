package com.trustpay.sentinel.models;

public final class ApiError {
    public String schema_version, request_id, error_code, message;
    public boolean retryable;
    public FieldError[] field_errors;

    public static final class FieldError {
        public String field, code;
    }
}
