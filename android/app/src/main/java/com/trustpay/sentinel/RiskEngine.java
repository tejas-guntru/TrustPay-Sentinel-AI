package com.trustpay.sentinel;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.Locale;
import java.util.UUID;

/** Illustrative offline rules, not a calibrated fraud detector. */
final class RiskEngine {
    static JSONObject analyze(String upi, java.math.BigDecimal amount, String note, String intent, String context) throws Exception {
        return analyze(upi,amount,note,intent,context,"unknown","unknown");
    }
    static JSONObject analyze(String upi, java.math.BigDecimal amount, String note, String intent, String context,
                              String purpose, String action) throws Exception {
        long start = System.nanoTime();
        String text = (note + " " + context).toLowerCase(Locale.ROOT);
        int score = 0;
        JSONArray reasons = new JSONArray(), codes = new JSONArray();
        boolean debit=action.equals("send")||action.equals("approve_collect");
        if (debit && (purpose.equals("refund") || intent.equals("receive"))) {
            score += 92; codes.put("INTENT_CONTRADICTION");
            reasons.put("A request to receive money is asking you to send or approve a payment.");
        } else if (intent.equals("receive") && action.equals("unknown")) {
            score += 55; codes.put("INTENT_CONTRADICTION"); reasons.put("Sending money conflicts with your stated intent to receive funds.");
        }
        String pressure=text.replaceAll("\\b(?:not|never|no)\\s+(?:urgent|immediately|right now)\\b"," ");
        if (java.util.regex.Pattern.compile("\\b(?:urgent|immediately|right now|act now|hurry|jaldi|ventane)\\b|వెంటనే|తక్షణమే|तुरंत|जल्दी|अभी").matcher(pressure).find()) {
            score += 20; codes.put("URGENCY"); reasons.put("The message contains urgency language that may pressure a decision.");
        }
        if (text.contains("do not tell") || text.contains("don't tell") || text.contains("secret")) {
            score += 20; codes.put("SECRECY"); reasons.put("The message discourages discussion or independent verification.");
        }
        if (text.contains("otp") || text.contains("upi pin")) {
            score += 20; codes.put("CREDENTIAL_MENTION"); reasons.put("The message mentions sensitive payment credentials. Never share them.");
        }
        score = Math.min(score, 100);
        if (reasons.length() == 0) reasons.put("No starter rule matched. This is not a guarantee of safety.");
        return new JSONObject().put("request_id", "TP-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase(Locale.ROOT))
            .put("upi_id", upi).put("amount", amount).put("risk_score", score)
            .put("risk_level", score >= 70 ? "high" : score >= 35 ? "medium" : "low")
            .put("reason_codes", codes).put("reasons", reasons)
            .put("missing_data", new JSONArray().put("Verified recipient identity").put("Historical journey evidence").put("QR verification").put("Verified community reports"))
            .put("recommended_action", "Pause and independently verify the recipient and purpose before paying.")
            .put("elapsed_ms", (System.nanoTime() - start) / 1_000_000.0).put("source", "On-device rule-based analysis");
    }
}
