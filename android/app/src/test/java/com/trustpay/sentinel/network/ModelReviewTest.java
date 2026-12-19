package com.trustpay.sentinel.network;
import com.trustpay.sentinel.models.Wire;
import org.junit.Test;
import static org.junit.Assert.*;

public class ModelReviewTest {
    private final String data="{\"schema_version\":\"3-review\",\"request_id\":\"10000000-0000-4000-8000-000000000001\",\"client_request_id\":\"demo\",\"status\":\"partial\",\"assessment\":null,\"model_outputs\":[{\"model_id\":\"3.5\",\"execution_status\":\"completed\",\"risk_score\":80,\"classification\":\"SCAM\",\"reason_codes\":[]}]}";
    @Test public void actualLabels() throws Exception{
        assertTrue(ModelReview.parse(Wire.read(data),"demo").getString("review").contains("SCAM"));
    }
    @Test public void invalidResults(){
        for(String bad:new String[]{data.replace("SCAM","SECRET"),data.replace("80,","180,"),data.replace("partial","completed"),data.replace("demo","wrong")})
            assertThrows(IllegalArgumentException.class,()->ModelReview.parse(Wire.read(bad),"demo"));
    }
}
