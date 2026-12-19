package com.trustpay.sentinel.models;

import org.json.JSONObject;
import org.json.JSONException;
import java.math.BigDecimal;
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

    public JSONObject json() throws JSONException {
        return new JSONObject().put("schema_version", "0.1").put("client_request_id", id)
            .put("input_type", "manual_payment").put("upi_id", upi)
            .put("amount_minor_units", paise).put("currency", "INR").put("note", note)
            .put("intent", intent).put("context", new JSONObject().put("source", source))
            .put("language", language).put("client_version", version);
    }
}
