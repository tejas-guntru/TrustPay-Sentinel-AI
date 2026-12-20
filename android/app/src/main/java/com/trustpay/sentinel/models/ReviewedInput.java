package com.trustpay.sentinel.models;

import com.google.gson.JsonObject;
import java.net.URI;
import java.net.URLDecoder;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.regex.*;

/** Text only. URI parsing never opens a link. */
public final class ReviewedInput {
    private ReviewedInput() {}
    private static final Pattern ADDRESS=Pattern.compile("[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9][A-Za-z0-9.-]*");
    public static boolean validId(String s) {
        return s.length()<=100 && ADDRESS.matcher(s).matches() && !s.contains("..")
            && !s.contains(".@") && !s.endsWith(".") && !s.endsWith("-") && !AnalysisRequest.sensitive(s);
    }
    public static String mask(String s) {
        return validId(s)?s.substring(0,1)+"***"+s.substring(s.indexOf('@')):"Check recipient";
    }
    public static boolean safe(String raw) {
        if(raw==null || raw.trim().isEmpty() || raw.codePointCount(0,raw.length())>500)return false;
        String decoded;
        try {decoded=URLDecoder.decode(raw.replace("+","%2B").replaceAll("%(?![a-fA-F0-9]{2})","%25"),"UTF-8");}
        catch(Exception e){return false;}
        for(String s:new String[]{raw,decoded}) {
            if(Pattern.compile("(?i)[\\x7f-\\x9f\\u202a-\\u202e\\u2066-\\u2069]|(?<![a-z])(?:otp|pin|cvv|ओटीपी|ఓటీపీ).{0,20}\\d|\\d.{0,10}(?:otp|pin|cvv)(?![a-z])|(?:\\d[ -]?){12,}|[?&](?:key|sig|auth|code|password|access_token|token|secret)=|https?://[^/ ]+@").matcher(s).find())return false;
            String probe=s.replaceAll("(?i)\\b(?:upi[ -]?)?(?:otp|pin|cvv)\\b(?!\\s*[:=-])","credential")
                .replaceAll("(?i)(?:\\bINR|₹|\\bRs\\.?|[?&]am=|amount[: ]+)\\s*\\d{1,7}(?:\\.\\d{1,2})?(?!\\d)|\\b\\d{1,7}\\s*(?:रुपये|రూపాయలు)|\\b(?:\\d{4}[-/]\\d\\d[-/]\\d\\d|\\d\\d[-/]\\d\\d[-/]\\d{4})\\b","number");
            if(AnalysisRequest.sensitive(probe))return false;
        }
        return true;
    }
    public static String preview(String raw) {
        if(!safe(raw))return "Remove private data or shorten to 500 characters.";
        StringBuilder out=new StringBuilder("Unverified claims");
        if(raw.regionMatches(true,0,"upi:",0,4)) {
            try {
                URI uri=new URI(raw);
                if(!"pay".equalsIgnoreCase(uri.getRawAuthority()) || !"".equals(uri.getRawPath()))out.append("\nUnexpected target");
                Set<String> seen=new HashSet<>();
                if(uri.getRawQuery()!=null)for(String pair:uri.getRawQuery().split("&",-1)) {
                    String[] fields=pair.split("=",2);
                    if(fields.length!=2){out.append("\nMalformed parameter");continue;}
                    String key=URLDecoder.decode(fields[0],"UTF-8").toLowerCase(Locale.ROOT);
                    String val=URLDecoder.decode(fields[1].replace("+","%2B"),"UTF-8");
                    if(!seen.add(key))out.append("\nDuplicate ").append(key);
                    if(key.equals("am"))try{AnalysisRequest.minor(val);}catch(Exception e){out.append("\nInvalid amount");}
                    out.append("\n").append(key).append(" • ").append(key.equals("pa")?mask(val):val);
                }
                if(!seen.contains("pa"))out.append("\nRecipient missing");
            } catch(Exception e){out.append("\nMalformed payment link");}
        } else {
            String[] labels={"Amount","Reference","Recipient","Status","Invoice"};
            String[] patterns={"₹|INR|Rs\\.|రూపాయలు|रुपये","reference|UTR|RRN|transaction id","recipient|paid to|merchant|@","success|failed|pending","issuer|invoice|purpose|due date"};
            for(int i=0;i<labels.length;i++){
                Matcher m=Pattern.compile("(?im)^.*?(?:"+patterns[i]+")[^\\n;]{0,65}",Pattern.MULTILINE).matcher(raw);
                out.append("\n").append(labels[i]).append(" • ").append(m.find()?m.group():"unclear");
            }
        }
        boolean te=Pattern.compile("[\\u0c00-\\u0c7f]").matcher(raw).find();
        boolean hi=Pattern.compile("[\\u0900-\\u097f]").matcher(raw).find();
        boolean latin=Pattern.compile("[a-zA-Z]").matcher(raw).find();
        out.append("\nScript hint • ").append((te&&hi)||((te||hi)&&latin)?"Mixed":te?"Telugu":hi?"Devanagari":latin?"Latin":"Unknown");
        return out.toString();
    }

    public static JsonObject create(String kind,String source,String language,String version,JsonObject context,JsonObject p) {
        JsonObject e=new JsonObject();
        context=context.deepCopy();
        context.addProperty("source",source);
        e.addProperty("input_type",kind);
        e.addProperty("input_source",source);
        e.addProperty("language",language);
        e.addProperty("client_request_id",UUID.randomUUID().toString());
        e.addProperty("client_version",version);
        e.addProperty("schema_version","1.0");
        SimpleDateFormat f=new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",Locale.ROOT);
        f.setTimeZone(TimeZone.getTimeZone("UTC"));
        e.addProperty("captured_at",f.format(new Date()));
        e.add("context",context);
        e.add("payload",p);
        if("manual_payment".equals(kind)){
            if(!validId(p.get("upi_id").getAsString()))throw new IllegalArgumentException();
            Wire.check("ManualPayment",p);
        }
        Wire.check("InputEnvelope",e);
        return e;
    }

    public static JsonObject envelope(String kind,String raw,String language,String version,JsonObject context) {
        if(!safe(raw))throw new IllegalArgumentException();
        String ref=UUID.randomUUID().toString();
        String source=kind.equals("sms")?"sms":kind.equals("qr_code")?"qr":kind.equals("scam_message")?"messaging_app":"manual";
        JsonObject p=new JsonObject();
        String schema;
        switch(kind) {
            case "upi_id":
                if(!validId(raw))throw new IllegalArgumentException();
                p.addProperty("identifier",raw);schema="UpiId";break;
            case "upi_link": case "url":
                schema=kind.equals("url")?"URL":"UpiLink";
                p.addProperty(kind.equals("url")?"url_text":"link_text",raw);
                p.addProperty("source_channel",source);break;
            case "qr_code":
                p.addProperty("decoded_content",raw);schema="QRCode";break;
            case "sms": case "scam_message":
                p.addProperty("sanitized_text",raw);p.addProperty("language",language);
                p.addProperty("source_channel",source);schema=kind.equals("sms")?"SMS":"ScamMessage";break;
            case "invoice":
                JsonObject fields=new JsonObject();
                fields.addProperty("description",raw);
                p.add("extracted_fields",fields);p.addProperty("evidence_reference",ref);schema="Invoice";break;
            case "payment_receipt": case "screenshot":
                p.addProperty("sanitized_extracted_text",raw);p.addProperty("evidence_reference",ref);
                schema=kind.equals("screenshot")?"Screenshot":"PaymentReceipt";
                if(kind.equals("payment_receipt"))p.addProperty("verification_provenance","unverified");
                break;
            case "voice_transcript":
                p.addProperty("sanitized_transcript",raw);p.addProperty("language",language);
                p.addProperty("consent_reference",ref);schema="VoiceTranscript";break;
            default:throw new IllegalArgumentException();
        }
        Wire.check(schema,p);
        return create(kind,source,language,version,context,p);
    }
}
