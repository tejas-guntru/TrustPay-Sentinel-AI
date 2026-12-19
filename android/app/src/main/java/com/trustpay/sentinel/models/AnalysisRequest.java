package com.trustpay.sentinel.models;

import org.json.JSONObject;
import org.json.JSONException;
import java.math.BigDecimal;
import java.util.Date;
import java.util.TimeZone;
import java.util.Locale;
import java.text.SimpleDateFormat;
import com.google.gson.JsonObject;
import java.util.UUID;
import java.util.regex.Pattern;

public final class AnalysisRequest {
    private static final Pattern PRIVATE = Pattern.compile(
        "(?i)(?:otp|pin|cvv)\\s*[:=-]?\\s*\\d{3,8}|(?:account|card)[ _-]?(?:no|number)\\b|\\b(?:otp|pin|password|passcode|secret|token|bearer|cvv|authorization)\\b|upi[ _-]?pin|api[ _-]?key|(?:\\d[ -]?){12,}|\\b\\d{4,8}\\b|[\\x00-\\x08\\x0b-\\x1f]");
    public final String upi, note, intent;
    public final long paise;
    private final String id = UUID.randomUUID().toString();
    private final String language, source, version;

    public static long minor(String raw) {
        if (!raw.matches("[0-9]{1,7}(?:\\.[0-9]{1,2})?")) throw new IllegalArgumentException();
        long amount = new BigDecimal(raw).movePointRight(2).longValueExact();
        if (amount < 1 || amount > 100000000L) throw new IllegalArgumentException();
        return amount;
    }

    public static boolean sensitive(String text) {
        return PRIVATE.matcher(text).find();
    }

    public AnalysisRequest(String upi, String amount, String note, String intent,
                           String source, String language, String version) {
        this.paise = minor(amount);
        if (upi.length() > 100 || !upi.matches("[a-zA-Z0-9][a-zA-Z0-9._-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*")
                || note.trim().isEmpty() || note.length() > 500 || sensitive(upi) || sensitive(note)
                || !intent.matches("receive|pay|unknown|send") || !language.matches("en|hi|te")
                || !source.matches("manual|sms|messaging_app|phone_call|email|qr|payment_app|other")
                || !version.matches("[0-9]{1,4}\\.[0-9]{1,4}\\.[0-9]{1,4}"))
            throw new IllegalArgumentException();
        this.upi = upi;
        this.note = note;
        this.intent = intent;
        this.source = source;
        this.language = language;
        this.version = version;
    }

    public String clientRequestId() { return id; }

    /** Convert a validated, flat 0.1 request without manufacturing a capture time. */
    public static JsonObject upgrade(JsonObject flat) {
        Wire.check("AnalysisRequest",flat);
        JsonObject current=flat.deepCopy();
        JsonObject payload=new JsonObject();
        for(String key:new String[]{"upi_id","amount_minor_units","currency","note","intent"})
            payload.add(key,current.remove(key));
        current.add("payload",payload);
        current.addProperty("schema_version","1.0");
        current.add("input_source",current.getAsJsonObject("context").get("source"));
        return current;
    }

    public static InputPayload parseEnvelope(String body) {
        JsonObject envelope=Wire.read(body);
        Wire.require(envelope.has("schema_version") && envelope.get("schema_version").isJsonPrimitive());
        if("0.1".equals(envelope.get("schema_version").getAsString())) envelope=upgrade(envelope);
        Wire.check("InputEnvelope",envelope);
        Wire.require("manual_payment".equals(envelope.get("input_type").getAsString()));
        Wire.require(envelope.get("input_source").equals(envelope.getAsJsonObject("context").get("source")));
        JsonObject payload=envelope.getAsJsonObject("payload");
        Wire.check("ManualPayment",payload);
        return new com.google.gson.Gson().fromJson(payload,InputPayload.class);
    }

    public String versionOne() throws JSONException {
        JsonObject current=upgrade(Wire.read(json().toString()));
        SimpleDateFormat format=new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",Locale.ROOT);
        format.setTimeZone(TimeZone.getTimeZone("UTC"));
        current.addProperty("captured_at",format.format(new Date(capturedAt)));
        Wire.check("InputEnvelope",current);
        return current.toString();
    }

    private final long capturedAt=System.currentTimeMillis();

    /** Retained for existing 0.1 callers. */
    public JSONObject json() throws JSONException {
        return new JSONObject().put("schema_version", "0.1").put("client_request_id", id)
            .put("input_type", "manual_payment").put("upi_id", upi)
            .put("amount_minor_units", paise).put("currency", "INR").put("note", note)
            .put("intent", intent).put("context", new JSONObject().put("source", source))
            .put("language", language).put("client_version", version);
    }
}
