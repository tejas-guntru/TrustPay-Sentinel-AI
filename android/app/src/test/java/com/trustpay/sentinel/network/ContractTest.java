package com.trustpay.sentinel.network;

import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import org.junit.Test;

import static org.junit.Assert.*;

public class ContractTest {
    private String fixture(String name) throws Exception {
        return new String(Files.readAllBytes(Paths.get("../../backend/contracts/examples", name+".json")),
                StandardCharsets.UTF_8);
    }

    @Test public void versionOne() throws Exception {
        AnalysisRequest request=new AnalysisRequest("demo@example","150.50","Refund verification","receive","manual","en","0.2.0");
        String body=request.versionOne();
        JsonObject generated=Wire.read(body);
        assertEquals(request.clientRequestId(),generated.get("client_request_id").getAsString());
        assertEquals(15050, AnalysisRequest.parseEnvelope(body).amount_minor_units);
        // Keep the actual Android serializer output available to the Python contract test.
        Path out=Paths.get("build/contracts/android-request.json");
        Files.createDirectories(out.getParent());
        Files.write(out,body.getBytes(StandardCharsets.UTF_8));
        JsonObject expected=Wire.read(fixture("request"));
        for(String key:new String[]{"client_request_id","captured_at"}) {
            generated.remove(key);
            expected.remove(key);
        }
        assertEquals(expected,generated);
    }

    @Test public void pythonRequests() throws Exception {
        for(String name:new String[]{"request","legacy"})
            assertEquals(15050,AnalysisRequest.parseEnvelope(fixture(name)).amount_minor_units);
    }

    @Test public void invalidRequests() throws Exception {
        for(String name:new String[]{"invalid_amount","invalid_enum","invalid_version"})
            assertThrows(IllegalArgumentException.class,()->AnalysisRequest.parseEnvelope(fixture(name)));
        for(String field:new String[]{"schema_version","input_source","payload","client_version"}) {
            JsonObject obj=Wire.read(fixture("request"));
            obj.remove(field);
            assertThrows(IllegalArgumentException.class,()->AnalysisRequest.parseEnvelope(obj.toString()));
        }
    }

    @Test public void invalidNumbersAndIdentity() throws Exception {
        for(String amount:new String[]{"1e1","1.0","-1","true","null","\"1\"","9999999999999999999","NaN"})
            assertThrows(IllegalArgumentException.class,()->AnalysisRequest.parseEnvelope(fixture("request").replace("15050",amount)));
        assertThrows(IllegalArgumentException.class,()->AnalysisRequest.parseEnvelope(fixture("request").replace("demo@example","invalid")));
        JsonObject obj=Wire.read(fixture("request"));
        obj.addProperty("user_id","fixture");
        assertThrows(IllegalArgumentException.class,()->AnalysisRequest.parseEnvelope(obj.toString()));
    }

    @Test public void nullUnavailable() throws Exception {
        AnalysisResponse response=Wire.parse(Wire.read(fixture("unavailable")),AnalysisResponse.class);
        assertNull(response.assessment);
        assertThrows(IllegalArgumentException.class,response::completedResult);
        ApiException unavailable=assertThrows(ApiException.class,()->ApiClient.parse("analyze",501,fixture("unavailable")));
        assertEquals(ApiException.http(501).getMessage(),unavailable.getMessage());
        assertTrue(unavailable.fallback);
        for(String name:new String[]{"invalid_score","invalid_status"})
            assertThrows(IllegalArgumentException.class,()->Wire.parse(Wire.read(fixture(name)),AnalysisResponse.class));
    }

    @Test public void modelResults() throws Exception {
        ModelOutput skipped=Wire.parse(Wire.read(fixture("skipped")),ModelOutput.class);
        assertNull(skipped.risk_score);
        assertNull(skipped.confidence);
        assertEquals(85,(int)Wire.parse(Wire.read(fixture("model")),ModelOutput.class).risk_score);
        JsonObject obj=Wire.read(fixture("skipped"));
        obj.addProperty("risk_score",0);
        assertThrows(IllegalArgumentException.class,()->Wire.parse(obj,ModelOutput.class));
        obj.remove("risk_score");
        assertThrows(IllegalArgumentException.class,()->Wire.parse(obj,ModelOutput.class));
    }

    @Test public void inconsistentResults() throws Exception {
        for(String key:new String[]{"confidence","risk_score","execution_time_ms"}) {
            JsonObject model=Wire.read(fixture("model"));
            model.addProperty(key,-1);
            assertThrows(IllegalArgumentException.class,()->Wire.parse(model,ModelOutput.class));
        }
        JsonObject obj=Wire.read(fixture("completed"));
        assertEquals(85,Wire.parse(obj,AnalysisResponse.class).completedResult().getInt("risk_score"));
        obj.getAsJsonObject("assessment").addProperty("status","partial");
        assertThrows(IllegalArgumentException.class,()->Wire.parse(obj,AnalysisResponse.class));
    }

    @Test public void evidence() throws Exception {
        JsonObject obj=Wire.read(fixture("evidence"));
        assertEquals("synthetic_fixture",Wire.parse(obj,EvidenceReference.class).source_type);
        obj.addProperty("verification_status","externally_verified");
        assertThrows(IllegalArgumentException.class,()->Wire.parse(obj,EvidenceReference.class));
    }

    @Test public void interventionAndError() throws Exception {
        assertTrue(Wire.parse(Wire.read(fixture("intervention")),InterventionRecommendation.class).requires_user_confirmation);
        JsonObject obj=Wire.read(fixture("error"));
        assertFalse(Wire.parse(obj,ApiError.class).retryable);
        obj.addProperty("trace","private");
        assertThrows(IllegalArgumentException.class,()->Wire.parse(obj,ApiError.class));
    }

    @Test public void duplicateKeysAndDepth() {
        assertThrows(IllegalArgumentException.class,()->Wire.read("{\"a\":1,\"a\":2}"));
        assertThrows(IllegalArgumentException.class,()->Wire.read("{\"a\":[[[[[[[[[[[[[[]]]]]]]]]]]]]]}"));
    }
}
