package com.trustpay.sentinel;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.trustpay.sentinel.models.ReviewedInput;
import com.trustpay.sentinel.network.ModelReview;
import java.math.BigDecimal;
import org.junit.Test;
import static org.junit.Assert.*;

public class CorrectionTest {
    private int score(String details,String purpose,String action)throws Exception{
        return RiskEngine.analyze("s***@demo",BigDecimal.ONE,"Lunch","send",details,purpose,action).getInt("risk_score");
    }
    @Test public void pressure()throws Exception{
        assertEquals(0,score("This is not urgent","personal","send"));
        assertEquals(20,score("तुरंत भेजें","personal","send"));
        assertEquals(20,score("వెంటనే పంపండి","personal","send"));
    }
    @Test public void refund()throws Exception{
        assertTrue(score("","refund","send")>=76);
        assertEquals(0,score("","refund","receive"));
    }
    @Test public void privacy(){
        assertTrue(ReviewedInput.safe("Shopping 2 bags"));
        assertTrue(ReviewedInput.safe("spin1@demo"));
        assertFalse(ReviewedInput.safe("OTP 000000"));
        assertTrue(ReviewedInput.safe("🙂".repeat(500)));
        assertFalse(ReviewedInput.safe("🙂".repeat(501)));
    }
    @Test public void aggregate()throws Exception{
        JsonObject v=JsonParser.parseString("{\"schema_version\":\"4-review\",\"request_id\":\"10000000-0000-4000-8000-000000000001\",\"client_request_id\":\"demo\",\"status\":\"partial\",\"assessment\":{\"level\":\"HIGH\",\"score\":70,\"provisional\":true},\"model_outputs\":[{\"model_id\":\"risk\",\"execution_status\":\"completed\",\"risk_score\":70,\"classification\":\"HIGH\",\"reason_codes\":[]}]}").getAsJsonObject();
        assertTrue(ModelReview.parse(v,"demo").getBoolean("pause"));
        v.getAsJsonObject("assessment").addProperty("score",1);
        assertThrows(IllegalArgumentException.class,()->ModelReview.parse(v,"demo"));
    }
}
