package com.trustpay.sentinel.network;

import com.google.gson.JsonObject;
import com.trustpay.sentinel.models.AnalysisRequest;
import com.trustpay.sentinel.models.AnalysisResponse;
import com.trustpay.sentinel.models.Wire;
import org.json.JSONObject;
import org.json.JSONArray;
import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** One cancellable call (or one health/readiness pair). No redirects or application retries. */
public final class ApiClient {
    private final String origin;
    private final int readTimeout;
    private volatile HttpURLConnection active;
    private volatile boolean cancelled;

    public ApiClient(String url, boolean debug) { this(url, debug, 18000); }

    ApiClient(String url, boolean debug, int timeout) {
        origin = ApiConfig.origin(url, debug);
        readTimeout = timeout;
    }

    public void cancel() {
        cancelled = true;
        HttpURLConnection connection = active;
        if (connection != null) new Thread(connection::disconnect).start();
    }

    public String check() throws ApiException {
        exchange("health", null);
        try {
            exchange("ready", null);
            return "Backend connected. Database ready. Detection availability is separate.";
        } catch (ApiException e) {
            throw new ApiException("Backend reachable. " + e.getMessage(), false);
        }
    }

    public JSONObject analyze(AnalysisRequest request) throws ApiException {
        try {
            JSONObject result = exchange("analyze", request.versionOne().getBytes(StandardCharsets.UTF_8));
            return result.put("source", "Backend analysis").put("upi_id", request.upi)
                    .put("amount", java.math.BigDecimal.valueOf(request.paise, 2))
                    .put("amount_minor_units", request.paise);
        } catch (IllegalArgumentException e) {
            throw ApiException.http(422);
        } catch (org.json.JSONException e) {
            throw ApiException.invalid();
        }
    }

    public JSONObject submit(JsonObject envelope) throws ApiException {
        Wire.check("InputEnvelope",envelope);
        return exchange("analyze",envelope.toString().getBytes(StandardCharsets.UTF_8));
    }

    private JSONObject exchange(String path, byte[] body) throws ApiException {
        if (body != null && body.length > 8192) throw ApiException.http(413);
        int code=0;
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(origin + "/api/" + path).openConnection();
            active = c;
            if (cancelled) throw new InterruptedIOException();
            c.setInstanceFollowRedirects(false);
            c.setUseCaches(false);
            c.setConnectTimeout(5000);
            c.setReadTimeout(readTimeout);
            c.setRequestProperty("Accept", "application/json");
            if (body != null) {
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                if(com.trustpay.sentinel.BuildConfig.DEBUG)c.setRequestProperty("X-TrustPay-Review","3");
                c.setFixedLengthStreamingMode(body.length);
                c.setRequestProperty("Content-Type", "application/json");
                try (OutputStream out = c.getOutputStream()) { out.write(body); }
            }
            code = c.getResponseCode();
            boolean fieldError = body!=null && code>=400 && code!=501;
            if (!fieldError && code != 200 && !(code == 501 && path.equals("analyze"))
                    && !(code == 503 && path.equals("ready"))) throw ApiException.http(code);
            InputStream stream = code >= 400 ? c.getErrorStream() : c.getInputStream();
            if (stream == null) throw fieldError ? ApiException.http(code) : ApiException.invalid();
            try (InputStream in = stream; ByteArrayOutputStream buf = new ByteArrayOutputStream()) {
                byte[] block = new byte[2048];
                int n;
                while ((n = in.read(block)) != -1) {
                    if (cancelled || buf.size() + n > 32768) throw ApiErrorMapper.malformed(code);
                    buf.write(block, 0, n);
                }
                String data = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(buf.toByteArray())).toString();
                String header=c.getHeaderField("X-Request-ID");
                if (fieldError) throw ApiErrorMapper.parse(code,data,header);
                if(body!=null && header!=null) {
                    try {
                        ApiErrorMapper.correlation(Wire.read(data).get("request_id").getAsString(),header);
                    } catch (RuntimeException malformed) { throw ApiException.invalid(); }
                }
                return parse(path, code, data, body == null ? null :
                        Wire.read(new String(body,StandardCharsets.UTF_8)).get("client_request_id").getAsString());
            }
        } catch (SocketTimeoutException e) {
            if(code>=400 && code<500) throw ApiException.http(code);
            throw new ApiException("NETWORK_TIMEOUT","Connection timed out. Retry or use local rules.",true,true,null);
        } catch (java.nio.charset.CharacterCodingException e) {
            throw ApiErrorMapper.malformed(code);
        } catch (IOException | SecurityException e) {
            if(code>=400 && code<500) throw ApiException.http(code);
            throw new ApiException("NETWORK_ERROR","Backend unreachable. Check the connection or use local rules.",true,true,null);
        } finally {
            HttpURLConnection connection = active;
            active = null;
            if (connection != null) connection.disconnect();
        }
    }

    private static void require(boolean valid) throws ApiException {
        if (!valid) throw ApiException.invalid();
    }

    private static String text(JSONObject o, String key) throws Exception {
        String value = (String)o.get(key);
        require(!value.trim().isEmpty());
        return value;
    }

    static JSONObject parse(String path, int code, String raw) throws ApiException {
        return parse(path,code,raw,null);
    }

    private static JSONObject parse(String path,int code,String raw,String expectedId) throws ApiException {
        try {
            JsonObject parsed = Wire.read(raw);
            if(code==200 && "analyze".equals(path) && "3-review".equals(parsed.get("schema_version").getAsString()))
                return ModelReview.parse(parsed,expectedId);
            if ("analyze".equals(path) && "1.0".equals(parsed.get("schema_version").getAsString())) {
                AnalysisResponse r=Wire.parse(parsed,AnalysisResponse.class);
                require("backend".equals(r.analysis_source));
                require(expectedId==null || expectedId.equals(r.client_request_id));
                if(expectedId!=null) ApiErrorMapper.correlation(r.request_id,null);
                if (code==501 && "analysis_unavailable".equals(r.status)) throw expectedId==null ? ApiException.http(501) : ApiErrorMapper.unavailable(r.request_id);
                require(code==200 && "completed".equals(r.status));
                return r.completedResult();
            }
            require(expectedId==null);
            require(parsed != null && raw.trim().startsWith("{"));
            JSONObject o = new JSONObject(parsed.toString());
            String status = text(o,"status");
            if (path.equals("health")) {
                require(code == 200 && status.equals("healthy") && text(o,"service").equals("trustpay-backend")
                        && text(o,"version").matches("[0-9]+\\.[0-9]+\\.[0-9]+"));
            } else if (path.equals("ready")) {
                String db = text(o,"database"), schema = text(o,"schema");
                if (code == 503 && status.equals("not_ready")) {
                    if (db.equals("connected") && schema.equals("outdated"))
                        throw new ApiException("Database migrations incomplete.", false);
                    if (db.equals("unavailable") && schema.equals("unknown"))
                        throw new ApiException("Database unavailable.", false);
                }
                require(code == 200 && status.equals("ready") && db.equals("connected") && schema.equals("current"));
            } else {
                require(text(o,"schema_version").equals("0.1") && text(o,"analysis_source").equals("backend"));
                UUID.fromString(text(o,"request_id"));
                String level = text(o,"risk_level"), action = text(o,"recommended_action");
                JSONArray reasons = o.getJSONArray("reasons");
                if (code == 501) {
                    require(status.equals("analysis_unavailable") && o.get("risk_score") == JSONObject.NULL
                            && o.get("confidence") == JSONObject.NULL && level.equals("unknown")
                            && reasons.length() == 0 && action.equals("insufficient_information"));
                    text(o,"message");
                    throw ApiErrorMapper.unavailable(o.getString("request_id"));
                }
                require(code == 200 && status.equals("completed") && level.matches("low|medium|high|critical"));
                require(o.get("risk_score") instanceof Integer && o.getInt("risk_score") >= 0 && o.getInt("risk_score") <= 100);
                require(o.get("confidence") instanceof Number && o.getDouble("confidence") >= 0 && o.getDouble("confidence") <= 1);
                require(reasons.length() > 0 && reasons.length() <= 20);
                for (int i=0; i<reasons.length(); i++)
                    require(reasons.get(i) instanceof String && !reasons.getString(i).trim().isEmpty()
                        && !AnalysisRequest.sensitive(reasons.getString(i)));
                require(!AnalysisRequest.sensitive(action));
                // Never copy arbitrary response fields into device history.
                return new JSONObject().put("request_id", o.getString("request_id"))
                    .put("risk_score",o.getInt("risk_score")).put("confidence",o.getDouble("confidence"))
                    .put("risk_level",level).put("reasons",reasons).put("recommended_action",action);
            }
            return o;
        } catch (ApiException e) {
            throw e;
        } catch (Exception e) {
            throw ApiException.invalid();
        }
    }
}
