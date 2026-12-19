package com.trustpay.sentinel.network;

import com.trustpay.sentinel.models.AnalysisRequest;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class ApiTest {
    private static final String HEALTH = "{\"status\":\"healthy\",\"service\":\"trustpay-backend\",\"version\":\"0.1.0\"}";
    private static final String READY = "{\"status\":\"ready\",\"database\":\"connected\",\"schema\":\"current\"}";

    private AnalysisRequest request() {
        return new AnalysisRequest("demo@example","150.50","Refund verification","receive","manual","en","0.2.0");
    }

    @Test public void contract() throws Exception {
        AnalysisRequest q = request();
        JSONObject o = new JSONObject(q.json().toString());
        assertEquals(15050, o.getLong("amount_minor_units"));
        assertFalse(o.has("amount"));
        assertEquals("manual",o.getJSONObject("context").getString("source"));
        assertEquals(1,o.getJSONObject("context").length());
        assertEquals("0.1",o.getString("schema_version"));
        assertEquals(q.json().getString("client_request_id"),o.getString("client_request_id"));
    }

    @Test public void exact() {
        assertEquals(15050, AnalysisRequest.minor("150.50"));
        assertEquals(100, AnalysisRequest.minor("1.00"));
        assertEquals(1, AnalysisRequest.minor("0.01"));
        for (String raw : new String[]{"-1","1e3","1.001","0","1.","abc","99999999999999999999999999"})
            assertThrows(IllegalArgumentException.class, () -> AnalysisRequest.minor(raw));
    }

    @Test public void urls() {
        for (String host : new String[]{"10.0.2.2","127.0.0.1","192.168.0.2","172.16.10.1"}) {
            String origin = "http://"+host+":8000";
            assertEquals(origin,ApiConfig.origin(origin+"/",true));
            assertThrows(IllegalArgumentException.class,()->ApiConfig.origin(origin,false));
        }
        assertEquals("https://example.invalid",ApiConfig.origin("https://example.invalid",false));
        for(String value : new String[]{"http://example.invalid","https://a:b@example.invalid",
                "https://example.invalid?key=x","http://10.0.0.500","ftp://localhost","http://10.0.0.1:99999"})
            assertThrows(IllegalArgumentException.class,()->ApiConfig.origin(value,true));
    }

    @Test public void sensitive() {
        for(String value : new String[]{"OTP 123456","OTP123456","account number 000000000","UPI PIN 0000","password example","0000 0000 0000 0000"})
            assertThrows(IllegalArgumentException.class,()->new AnalysisRequest("demo@example","1",value,"receive","manual","te","0.2.0"));
    }

    @Test public void duplicateAndStale() {
        RequestGate gate = new RequestGate();
        long first=gate.start();
        assertEquals(0,gate.start());
        gate.cancel();
        long next=gate.start();
        assertFalse(gate.finish(first));
        assertTrue(gate.finish(next));
        assertFalse(gate.finish(next));
    }

    @Test public void fallback() {
        for(int code:new int[]{400,401,403,413,415,422}) assertFalse(ApiException.http(code).fallback);
        for(int code:new int[]{429,500,501,503}) assertTrue(ApiException.http(code).fallback);
    }

    @Test public void healthAndReadiness() throws Exception {
        assertEquals("healthy",ApiClient.parse("health",200,HEALTH).getString("status"));
        assertEquals("current",ApiClient.parse("ready",200,READY).getString("schema"));
        for(String state:new String[]{"connected","unavailable"}) {
            String schema = state.equals("connected")?"outdated":"unknown";
            String body = "{\"status\":\"not_ready\",\"database\":\""+state+"\",\"schema\":\""+schema+"\"}";
            ApiException ex=assertThrows(ApiException.class,()->ApiClient.parse("ready",503,body));
            assertTrue(ex.getMessage().contains(state.equals("connected")?"migrations":"unavailable"));
        }
    }

    @Test public void malformed() {
        for(String body:new String[]{"{","{}","null","[]",HEALTH+" garbage",HEALTH.replace('"','\'')})
            assertThrows(ApiException.class,()->ApiClient.parse("health",200,body));
        assertThrows(ApiException.class,()->ApiClient.parse("analyze",200,"{\"risk_score\":0}"));
    }

    @Test public void unavailable() throws Exception {
        String body="{\"schema_version\":\"0.1\",\"request_id\":\"00000000-0000-4000-8000-000000000001\","
                +"\"status\":\"analysis_unavailable\",\"analysis_source\":\"backend\",\"risk_score\":null,"
                +"\"confidence\":null,\"risk_level\":\"unknown\",\"reasons\":[],"
                +"\"recommended_action\":\"insufficient_information\",\"message\":\"Unavailable\"}";
        ApiException ex=assertThrows(ApiException.class,()->ApiClient.parse("analyze",501,body));
        assertEquals(ApiException.http(501).getMessage(),ex.getMessage());
        assertTrue(ex.fallback);
        assertThrows(ApiException.class,()->ApiClient.parse("analyze",200,body));
        assertTrue(assertThrows(ApiException.class,()->ApiClient.parse("analyze",501,
                body.replace("null","0"))).getMessage().startsWith("Invalid"));
    }

    @Test public void mockHttp() throws Exception {
        ServerSocket server = new ServerSocket(0, 5, InetAddress.getByName("127.0.0.1"));
        String url="http://127.0.0.1:"+server.getLocalPort();
        Thread mock=new Thread(()->{
            try {
                for(String data : new String[]{HEALTH, READY, ""}) {
                    try(Socket s=server.accept()) {
                        BufferedReader in=new BufferedReader(new InputStreamReader(s.getInputStream(),StandardCharsets.UTF_8));
                        String line;
                        while ((line=in.readLine())!=null && !line.isEmpty()) {}
                        if(data.isEmpty())Thread.sleep(350);
                        String reply="HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "+data.length()+"\r\n\r\n"+data;
                        s.getOutputStream().write(reply.getBytes(StandardCharsets.UTF_8));
                    }
                }
            } catch(Exception ignored) {}
        });
        mock.setDaemon(true);
        mock.start();
        try {
            assertTrue(new ApiClient(url,true).check().contains("Database ready"));
            ApiException error=assertThrows(ApiException.class,()->new ApiClient(url,true,50).analyze(request()));
            assertTrue(error.getMessage().contains("timed out"));
        } finally {server.close();}
        assertTrue(assertThrows(ApiException.class,()->new ApiClient(url,true).analyze(request())).fallback);
    }
}
