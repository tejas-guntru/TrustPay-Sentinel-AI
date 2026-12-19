package com.trustpay.sentinel.network;

/** Safe UI error. Request IDs are accepted only after validation by the mapper. */
public final class ApiException extends Exception {
    public final boolean fallback, retryable;
    public final String code, requestId;

    public ApiException(String message, boolean fallback) {
        this("NETWORK_ERROR", message, fallback, fallback, null);
    }

    ApiException(String code, String message, boolean retryable, boolean fallback, String requestId) {
        super(message);
        this.code=code;
        this.retryable=retryable;
        this.fallback=fallback;
        this.requestId=requestId;
    }

    public String display() {
        return requestId==null ? getMessage() : getMessage()+" Reference: "+requestId;
    }

    public static ApiException http(int code) {
        return ApiErrorMapper.http(code);
    }

    public static ApiException invalid() {
        return new ApiException("INVALID_RESPONSE","Invalid or incomplete backend response.",true,true,null);
    }
}
