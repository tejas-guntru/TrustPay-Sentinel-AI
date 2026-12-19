package com.trustpay.sentinel.models;

import com.google.gson.*;
import com.google.gson.stream.JsonReader;
import com.google.gson.stream.JsonToken;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Locale;

/** Small validator for the subset emitted by app.contracts.generate. */
public final class Wire {
    private static final Gson GSON = new GsonBuilder().serializeNulls().create();
    private static final JsonObject RULES = load();

    private static JsonObject load() {
        try (InputStream stream = Wire.class.getResourceAsStream("/trustpay-contracts.json")) {
            if (stream == null) throw new IllegalStateException("Contract bundle missing");
            return JsonParser.parseReader(new InputStreamReader(stream, StandardCharsets.UTF_8)).getAsJsonObject();
        } catch (IOException e) { throw new IllegalStateException("Contract bundle unreadable"); }
    }

    static void require(boolean condition) {
        if (!condition) throw new IllegalArgumentException("Invalid contract");
    }

    public static JsonObject read(String raw) {
        require(raw.length() <= 32768 && raw.getBytes(StandardCharsets.UTF_8).length <= 32768);
        try (JsonReader in = new JsonReader(new StringReader(raw))) {
            in.setStrictness(Strictness.STRICT);
            JsonElement node = read(in,0);
            require(node.isJsonObject() && in.peek()==JsonToken.END_DOCUMENT);
            return node.getAsJsonObject();
        } catch (IOException | RuntimeException e) { throw new IllegalArgumentException("Invalid JSON"); }
    }

    private static JsonElement read(JsonReader in,int depth) throws IOException {
        require(depth <= 12);
        switch(in.peek()) {
            case BEGIN_OBJECT:
                JsonObject obj=new JsonObject();
                in.beginObject();
                while(in.hasNext()) {
                    String name=in.nextName();
                    require(!obj.has(name) && obj.size()<32);
                    obj.add(name,read(in,depth+1));
                }
                in.endObject();
                return obj;
            case BEGIN_ARRAY:
                JsonArray list=new JsonArray();
                in.beginArray();
                while(in.hasNext()) {
                    require(list.size()<64);
                    list.add(read(in,depth+1));
                }
                in.endArray();
                return list;
            case STRING: return new JsonPrimitive(in.nextString());
            case NUMBER:
                String number=in.nextString();
                require(number.length()<=64 && Double.isFinite(Double.parseDouble(number)));
                return JsonParser.parseString(number);
            case BOOLEAN: return new JsonPrimitive(in.nextBoolean());
            case NULL: in.nextNull(); return JsonNull.INSTANCE;
            default: throw new IllegalArgumentException();
        }
    }

    private static boolean date(String value) {
        if (!value.matches("\\d{4}-\\d\\d-\\d\\dT\\d\\d:\\d\\d:\\d\\d(\\.\\d{1,6})?(Z|[+-]\\d\\d:\\d\\d)")) return false;
        SimpleDateFormat f=new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX",Locale.ROOT);
        f.setLenient(false);
        try { f.parse(value.replaceFirst("\\.\\d+", "")); return true; }
        catch(java.text.ParseException e) { return false; }
    }

    private static void validate(JsonObject rule, JsonElement v) {
        if(rule.has("$ref")) {
            validate(RULES.getAsJsonObject(rule.get("$ref").getAsString().substring(8)),v);
            return;
        }
        if(rule.has("anyOf")) {
            for(JsonElement option:rule.getAsJsonArray("anyOf")) {
                try { validate(option.getAsJsonObject(),v); return; }
                catch(IllegalArgumentException ignored) { }
            }
            throw new IllegalArgumentException("No matching type");
        }
        if(rule.has("const")) require(rule.get("const").equals(v));
        if(rule.has("enum")) require(rule.getAsJsonArray("enum").contains(v));
        switch(rule.get("type").getAsString()) {
            case "null": require(v.isJsonNull()); break;
            case "object":
                require(v.isJsonObject());
                JsonObject obj=v.getAsJsonObject(), fields=rule.getAsJsonObject("properties");
                if(rule.has("required")) for(JsonElement key:rule.getAsJsonArray("required"))
                    require(obj.has(key.getAsString()));
                for(String key:obj.keySet()) {
                    require(fields.has(key));
                    validate(fields.getAsJsonObject(key),obj.get(key));
                }
                break;
            case "array":
                require(v.isJsonArray());
                JsonArray list=v.getAsJsonArray();
                require(list.size()<=rule.get("maxItems").getAsInt());
                for(JsonElement item:list) validate(rule.getAsJsonObject("items"),item);
                break;
            case "string":
                require(v.isJsonPrimitive() && v.getAsJsonPrimitive().isString());
                String text=v.getAsString();
                require(!text.trim().isEmpty() && text.codePointCount(0,text.length())<=500);
                if(rule.has("maxLength"))require(text.codePointCount(0,text.length())<=rule.get("maxLength").getAsInt());
                if(rule.has("pattern")) require(text.matches(rule.get("pattern").getAsString()));
                if(rule.has("format")) require(date(text));
                else if(!rule.has("enum") && !rule.has("const")) {
                    require(!AnalysisRequest.sensitive(text) || text.matches("(?i)[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}"));
                    require(!text.matches("(?is).*(?:file://|https?://[^/ ]+@|[?&](?:key|sig|access_token)=|[a-z]:\\\\|(?:^|\\s)/(?:home|var|tmp|data)/|(?:otp|password|token|secret|pin|cvv)[_:-]).*"));
                }
                break;
            case "boolean": require(v.isJsonPrimitive() && v.getAsJsonPrimitive().isBoolean()); break;
            case "integer": case "number":
                require(v.isJsonPrimitive() && v.getAsJsonPrimitive().isNumber());
                if(rule.get("type").getAsString().equals("integer")) require(v.getAsString().matches("-?[0-9]+"));
                if(rule.has("minimum")) require(v.getAsBigDecimal().compareTo(rule.get("minimum").getAsBigDecimal())>=0);
                if(rule.has("maximum")) require(v.getAsBigDecimal().compareTo(rule.get("maximum").getAsBigDecimal())<=0);
                break;
            default: throw new IllegalArgumentException("Unsupported contract type");
        }
    }

    public static void check(String name, JsonObject obj) { validate(RULES.getAsJsonObject(name),obj); }

    public static <T> T parse(JsonObject obj, Class<T> type) {
        check(type.getSimpleName(),obj);
        T value=GSON.fromJson(obj,type);
        if(value instanceof Checked) ((Checked)value).verify();
        return value;
    }

    public interface Checked { void verify(); }
}
