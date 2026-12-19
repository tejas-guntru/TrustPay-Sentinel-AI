package com.trustpay.sentinel.network;

import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.*;
import org.junit.Test;
import static org.junit.Assert.*;

public class InputTest {
    private JsonObject build(String kind,String raw){
        return ReviewedInput.envelope(kind,raw,"en","0.2.0",new JsonObject());
    }
    @Test public void address(){
        assertEquals("d***@New",ReviewedInput.mask("demo@New"));
        for(String bad:new String[]{"abc@@demo","a @b","a..x@b","a@b-","a@b\n","@b"})assertFalse(ReviewedInput.validId(bad));
    }
    @Test public void money(){
        assertEquals(1,AnalysisRequest.minor("0.01"));
        assertEquals(15050,AnalysisRequest.minor("150.50"));
        for(String bad:new String[]{"1.001","1,00","0","-1","9999999999"})
            assertThrows(IllegalArgumentException.class,()->AnalysisRequest.minor(bad));
    }
    @Test public void sharedConflict() throws Exception {
        String json=new String(java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(
            "../../backend/contracts/examples/qr_conflict.json")), java.nio.charset.StandardCharsets.UTF_8);
        JsonObject e=Wire.read(json);
        Wire.check("InputEnvelope",e);
        assertTrue(ReviewedInput.preview(e.getAsJsonObject("payload").get("decoded_content").getAsString()).contains("Duplicate am"));
    }
    @Test public void qr(){
        String uri="upi://pay?pa=demo%40example&am=1500&am=20";
        assertTrue(ReviewedInput.preview(uri).contains("Duplicate am"));
        assertEquals(uri,build("qr_code",uri).getAsJsonObject("payload").get("decoded_content").getAsString());
        build("upi_link",uri);
    }
    @Test public void message(){
        build("sms","तुरंत 500 रुपये भेजें");
        build("scam_message","వెంటనే 500 రూపాయలు పంపండి");
        build("url","https://example.invalid/a");
        build("upi_id","demo@example");
    }
    @Test public void privacy(){
        assertTrue(ReviewedInput.safe("Someone asked for my OTP"));
        for(String bad:new String[]{"OTP 123456","UPI PIN 1234","CVV: 123","%4fTP%201234","1234 5678 9012 3456","abc\u0000x","https://x/?token=value"})
            assertFalse(bad,ReviewedInput.safe(bad));
    }
    @Test public void receipt(){
        String receipt="Success\nINR 2500\nReference: DEMO-ABC\nRecipient: Demo";
        assertTrue(ReviewedInput.preview(receipt).contains("DEMO-ABC"));
        build("screenshot",receipt);
        build("payment_receipt",receipt);
    }
    @Test public void invoice(){
        JsonObject p=build("invoice","Invoice: ABC\nTotal INR 1500").getAsJsonObject("payload");
        assertFalse(p.has("amount_minor_units"));
    }
    @Test public void voice(){
        assertTrue(build("voice_transcript","Send INR 500 now").getAsJsonObject("payload").has("consent_reference"));
        assertThrows(IllegalArgumentException.class,()->build("voice_transcript",""));
    }
}
