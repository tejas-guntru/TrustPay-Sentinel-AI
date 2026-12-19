package com.trustpay.sentinel.network;

import com.google.gson.*;
import java.util.*;
import org.json.JSONObject;

/** Interpret only known protocol labels. Do not persist or present a fused verdict. */
public final class ModelReview {
    private static final String[] names={"Payment intent","Contradiction","Familiarity","Amount anomaly",
        "Message","Multilingual","QR threat","URL indicators","Merchant identity","Behaviour",
        "Reputation","Receipt","Purpose","Voice transcript"};
    private static final Set<String> labels=new HashSet<>(Arrays.asList((
        "SEND_MONEY RECEIVE_REFUND BILL_PAYMENT MERCHANT_PURCHASE RECEIVE_PAYMENT ACCOUNT_VERIFICATION CLAIM_REWARD CONFUSED_OR_COERCED RECURRING_PAYMENT UNKNOWN "+
        "CONTRADICTION NO_CONTRADICTION KNOWN_SCAM_PATTERN FAMILIAR PARTIALLY_FAMILIAR UNFAMILIAR UNFAMILIAR_PATTERN ANOMALY NORMAL SCAM REVIEW LEGIT QR_REVIEW QR_PARSED URL_REVIEW NO_LEXICAL_FLAG MATCH MISMATCH "+
        "BLACKLISTED TRUSTED MOSTLY_TRUSTED SUSPICIOUS HIGH_RISK CONFIRMATION_MISMATCH RECEIPT_INCONSISTENT PAYMENT_UNVERIFIED RECEIPT_CONSISTENT UNSPECIFIED REFUND_MISMATCH PURPOSE_AMOUNT_MISMATCH LOW_CLARITY RENT FOOD_GROCERY UTILITY_BILL P2P_SPLIT SERVICE_PAYMENT MEDICAL TRANSCRIPT_WARNING CRITICAL HIGH MEDIUM LOW FRAUD").split(" ")));
    private static void check(boolean ok){if(!ok)throw new IllegalArgumentException();}
    private static String name(String id){
        if(id.matches("3\\.(?:[1-9]|1[0-4])"))return names[Integer.parseInt(id.substring(2))-1];
        if(!id.matches("graph|cluster|account|history|risk|fraud"))throw new IllegalArgumentException();
        return id.equals("risk")?"Provisional risk":id;
    }
    public static JSONObject parse(JsonObject obj,String client) throws Exception {
        check("3-review".equals(obj.get("schema_version").getAsString()) && "partial".equals(obj.get("status").getAsString()));
        check(client!=null && client.equals(obj.get("client_request_id").getAsString()) && obj.get("assessment").isJsonNull());
        String id=ApiErrorMapper.correlation(obj.get("request_id").getAsString(),null);
        JsonArray outputs=obj.getAsJsonArray("model_outputs");
        check(outputs.size()>0 && outputs.size()<=20);
        Set<String> seen=new HashSet<>();
        StringBuilder body=new StringBuilder("Synthetic training • uncalibrated contributions, no final decision. Independently verify before paying.\n");
        StringBuilder gaps=new StringBuilder();
        for(JsonElement item:outputs){
            JsonObject result=item.getAsJsonObject();
            String key=result.get("model_id").getAsString(),title=name(key);
            check(seen.add(key));
            String state=result.get("execution_status").getAsString();
            JsonElement score=result.get("risk_score");
            if("completed".equals(state)){
                String label=result.get("classification").getAsString();
                check(labels.contains(label) && score.isJsonPrimitive() && score.getAsJsonPrimitive().isNumber()
                    && score.toString().matches("100|[1-9]?[0-9]"));
                body.append("\n").append(title).append("   ·   ").append(score).append("/100\n")
                    .append(label.replace('_',' ')).append("\n");
                for(JsonElement reason:result.getAsJsonArray("reason_codes")){
                    String code=reason.getAsString();
                    if(code.matches("UNUSUAL_AMOUNT|SUSPICIOUS_URGENCY|SECRECY_REQUEST|CREDENTIAL_REQUEST|PAYMENT_INTENT_CONTRADICTION|RECIPIENT_IDENTITY_MISMATCH|SUSPICIOUS_QR_CONTENT|SUSPICIOUS_URL|PAYMENT_CONFIRMATION_UNVERIFIED|PAYMENT_PURPOSE_MISMATCH|UNKNOWN_RECIPIENT"))
                        body.append("• ").append(code.toLowerCase(Locale.ROOT).replace('_',' ')).append("\n");
                }
            }else{
                check(score.isJsonNull() && state.matches("skipped|insufficient_evidence|failed"));
                if(!state.equals("skipped"))gaps.append("\n").append(title).append(" — ").append(state.replace('_',' '));
            }
        }
        return new JSONObject().put("review",body.append(gaps).append("\n\nReference: ").append(id).toString());
    }
}
