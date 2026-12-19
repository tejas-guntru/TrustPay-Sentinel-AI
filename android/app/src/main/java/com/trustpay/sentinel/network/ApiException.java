package com.trustpay.sentinel.network;

public final class ApiException extends Exception {
    public final boolean fallback;

    public ApiException(String message, boolean fallback) {
        super(message);
        this.fallback = fallback;
    }

    public static ApiException http(int code) {
        switch (code) {
            case 400: case 413: case 415: return new ApiException("Invalid request. Check the fields and size.", false);
            case 401: return new ApiException("Authentication required.", false);
            case 403: return new ApiException("Access denied.", false);
            case 422: return new ApiException("Validation failed. Correct the fields and remove sensitive details.", false);
            case 429: return new ApiException("Request limit reached. Retry later.", true);
            case 501: return new ApiException("Backend fraud detection is not yet available.", true);
            case 503: return new ApiException("Service unavailable. Retry later.", true);
            default: return new ApiException("Backend error. Retry later.", code >= 500);
        }
    }

    public static ApiException invalid() {
        return new ApiException("Invalid or incomplete backend response.", true);
    }
}
