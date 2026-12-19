package com.trustpay.sentinel.network;

import org.junit.Test;
import static org.junit.Assert.*;

public class RecoveryTest {
    private static final String ID="10000000-0000-4000-8000-000000000001";

    private static String body(String code,boolean retry) {
        return "{\"schema_version\":\"1.0\",\"request_id\":\""+ID+"\",\"error_code\":\""+code
            +"\",\"message\":\"private-marker\",\"field_errors\":[],\"retryable\":"+retry+"}";
    }

    @Test public void timeout() {
        ApiException e=ApiErrorMapper.parse(504,body("EXECUTION_TIMEOUT",true),ID);
        assertTrue(e.retryable && e.fallback);
        assertEquals("EXECUTION_TIMEOUT",e.code);
        assertTrue(e.display().contains(ID));
        assertFalse(e.display().contains("private-marker"));
    }

    @Test public void invalidInput() {
        for(String code:new String[]{"INVALID_INPUT","INVALID_AMOUNT","INVALID_UPI_ID","UNSUPPORTED_INPUT",
                "UNSUPPORTED_VERSION","INVALID_REQUEST_ID","VALIDATION_FAILED"}) {
            ApiException e=ApiErrorMapper.parse(422,body(code,false),ID);
            assertEquals(code,e.code);
            assertFalse(e.fallback || e.retryable);
        }
    }

    @Test public void noValidationBypass() {
        for(String raw:new String[]{"{","{}",body("FUTURE_ERROR",true),body("INVALID_AMOUNT",true),
                body("EXECUTION_TIMEOUT",true),body("INVALID_AMOUNT",false).replace(ID,"bad")}) {
            ApiException e=ApiErrorMapper.parse(422,raw,ID);
            assertFalse(e.retryable || e.fallback);
            assertNull(e.requestId);
        }
    }

    @Test public void mismatchedCorrelation() {
        assertEquals("INVALID_RESPONSE",ApiErrorMapper.parse(500,body("INTERNAL_ERROR",false),"other").code);
        assertEquals("INVALID_RESPONSE",ApiErrorMapper.parse(500,body("INTERNAL_ERROR",false),ID+"\n").code);
    }

    @Test public void cancelled() {
        ApiException e=ApiErrorMapper.parse(409,body("EXECUTION_CANCELLED",false),ID);
        assertFalse(e.fallback || e.retryable);
        assertEquals(ID,e.requestId);
        RequestGate gate=new RequestGate();
        long first=gate.start();
        assertEquals(0,gate.start());
        gate.cancel();
        gate.cancel();
        long second=gate.start();
        assertFalse(gate.finish(first));
        assertTrue(gate.finish(second));
    }

    @Test public void serviceFailure() {
        ApiException db=ApiErrorMapper.parse(503,body("DATABASE_UNAVAILABLE",true),ID);
        assertTrue(db.fallback && db.retryable);
        ApiException e=ApiErrorMapper.parse(500,body("INTERNAL_ERROR",false),ID);
        assertTrue(e.fallback);
        assertFalse(e.retryable);
        assertFalse(e.display().contains("private-marker"));
        assertEquals(ID,e.requestId);
    }

    @Test public void unavailableAndConflict() {
        assertTrue(ApiErrorMapper.unavailable(ID).fallback);
        assertFalse(ApiErrorMapper.unavailable(ID).retryable);
        assertFalse(ApiException.http(409).fallback);
        assertTrue(ApiException.http(504).retryable);
    }
}
